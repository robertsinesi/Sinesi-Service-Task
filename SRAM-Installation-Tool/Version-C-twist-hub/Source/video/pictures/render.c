// Small software renderer for the tool's pictures: rasteriser with 2x2 supersampling, soft shadow map, ambient occlusion,
// a studio environment for steel and plastic, section cuts and see-through parts.  gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef struct { float x, y, z; } v3;
static inline v3 V(float a, float b, float c) { v3 r = {a, b, c}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x+b.x, a.y+b.y, a.z+b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x-b.x, a.y-b.y, a.z-b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x*s, a.y*s, a.z*s); }
static inline v3 mulv(v3 a, v3 b) { return V(a.x*b.x, a.y*b.y, a.z*b.z); }
static inline float dot(v3 a, v3 b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
static inline v3 cross(v3 a, v3 b) { return V(a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x); }
static inline v3 norm(v3 a) { float l = dot(a, a); return l > 0 ? mul(a, 1.0f / sqrtf(l)) : a; }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float smooth(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }

typedef struct {            // one object; must match the numpy dtype in scene.py
    float m[12];            // rows of the 3x4 model matrix
    float col[3], metal, rough, emis, alpha, edge;
    int visible, clip, bend, shadow;   // bend: 0 none, 1 table A, 2 table B; shadow: casts a shadow
} obj_t;
typedef struct {
    float eye[3], right[3], up[3], fwd[3]; float fx, cx, cy, ortho;   // fx in output pixels; ortho > 0: parallel projection, mm per pixel = 1/ortho
    float light[3], key, amb, lc[3], lr;       // light direction (towards the light), centre and radius the shadow map covers
    float plane[4], capcol[3], capmix;         // section plane
    float bg0[3], bg1[3], fog0, fog1, ao_r, ao_s, edge_w, floorfade; float focus[3];
    float bx0, bdx; int bn;                    // bend tables
    int floor_obj;
} cam_t;
typedef struct { float iw[3], b1[3], b2[3], cl[3]; int tri; int16_t obj; int8_t back, clip; } rt_t;   // raster triangle: linear functions of screen x, y

static int W, H, SW, SH, SM = 3072;
static float *Z; static int *ID; static float *SMAP; static float *AO, *AO2; static float *ACC; static uint8_t *LUT;
static rt_t *RT = 0; static int nRT = 0, capRT = 0; static v3 *PW = 0, *NW = 0; static int capV = 0;
#define SS 2
void init(int w, int h) {
    W = w; H = h; SW = w * SS; SH = h * SS;
    free(Z); free(ID); free(SMAP); free(AO); free(AO2); free(ACC); free(LUT);
    Z = malloc(sizeof(float) * SW * SH); ID = malloc(sizeof(int) * SW * SH); SMAP = malloc(sizeof(float) * SM * SM);
    AO = malloc(sizeof(float) * W * H); AO2 = malloc(sizeof(float) * W * H); ACC = malloc(sizeof(float) * 3 * W * H); LUT = malloc(4097);
    for (int i = 0; i <= 4096; i++) { float x = i / 4096.0f; x = x <= .0031308f ? 12.92f * x : 1.055f * powf(x, 1 / 2.4f) - .055f; LUT[i] = (uint8_t)(x * 255 + .5f); }
}
static inline float bend(const float *tab, float x0, float dx, int n, float x) {
    float t = (x - x0) / dx; if (t < 0) t = 0; if (t > n - 1.001f) t = n - 1.001f; int i = (int)t; t -= i; return tab[i] * (1 - t) + tab[i + 1] * t;
}
static void push(rt_t *r) { if (nRT == capRT) { capRT = capRT ? capRT * 2 : 400000; RT = realloc(RT, sizeof(rt_t) * capRT); } RT[nRT++] = *r; }
static inline void solve3(const float *x, const float *y, const float *q, float det, float *o) {   // plane through three screen points
    o[0] = ((q[1]-q[0])*(y[2]-y[0]) - (q[2]-q[0])*(y[1]-y[0])) * det;
    o[1] = ((q[2]-q[0])*(x[1]-x[0]) - (q[1]-q[0])*(x[2]-x[0])) * det;
    o[2] = q[0] - o[0]*x[0] - o[1]*y[0];
}
typedef struct { int n, cap; int *a; } bin_t;
static void raster(const rt_t *R, const float (*XY)[6], int n, float *z, int *id, int w, int h, int bh) {
    int nb = (h + bh - 1) / bh; bin_t *B = calloc(nb, sizeof(bin_t));
    for (int i = 0; i < n; i++) {
        const float *p = XY[i]; float y0 = fminf(p[1], fminf(p[3], p[5])), y1 = fmaxf(p[1], fmaxf(p[3], p[5]));
        int a = (int)floorf(y0 / bh), b = (int)floorf(y1 / bh); if (b < 0 || a >= nb) continue; if (a < 0) a = 0; if (b >= nb) b = nb - 1;
        for (int k = a; k <= b; k++) { bin_t *q = B + k; if (q->n == q->cap) { q->cap = q->cap ? q->cap * 2 : 1024; q->a = realloc(q->a, q->cap * sizeof(int)); } q->a[q->n++] = i; }
    }
    #pragma omp parallel for schedule(dynamic, 1)
    for (int k = 0; k < nb; k++) {
        int Y0 = k * bh, Y1 = Y0 + bh < h ? Y0 + bh : h;
        for (int q = 0; q < B[k].n; q++) {
            int i = B[k].a[q]; const float *p = XY[i]; const rt_t *t = R + i;
            float ymin = fminf(p[1], fminf(p[3], p[5])), ymax = fmaxf(p[1], fmaxf(p[3], p[5]));
            int a = (int)ceilf(ymin - .5f), b = (int)floorf(ymax - .5f); if (a < Y0) a = Y0; if (b >= Y1) b = Y1 - 1;
            for (int y = a; y <= b; y++) {
                float fy = y + .5f, x0 = 1e9f, x1 = -1e9f;
                for (int e = 0; e < 3; e++) {
                    float ax = p[2*e], ay = p[2*e+1], bx = p[(2*e+2)%6], by = p[(2*e+3)%6];
                    if ((ay <= fy && by > fy) || (by <= fy && ay > fy)) { float x = ax + (fy - ay) * (bx - ax) / (by - ay); if (x < x0) x0 = x; if (x > x1) x1 = x; }
                }
                if (x1 < x0) continue;
                int xa = (int)ceilf(x0 - .5f), xb = (int)ceilf(x1 - .5f) - 1; if (xa < 0) xa = 0; if (xb >= w) xb = w - 1;
                float zb = t->iw[1] * fy + t->iw[2], *zr = z + (size_t)y * w; int *ir = id ? id + (size_t)y * w : 0;
                if (t->clip) {
                    float cb = t->cl[1] * fy + t->cl[2];
                    for (int x = xa; x <= xb; x++) { float fx = x + .5f, v = t->iw[0] * fx + zb; if (v > zr[x] && t->cl[0] * fx + cb >= 0) { zr[x] = v; if (ir) ir[x] = i; } }
                } else if (ir) for (int x = xa; x <= xb; x++) { float v = t->iw[0] * (x + .5f) + zb; if (v > zr[x]) { zr[x] = v; ir[x] = i; } }
                else for (int x = xa; x <= xb; x++) { float v = t->iw[0] * (x + .5f) + zb; zr[x] = v > zr[x] ? v : zr[x]; }
            }
        }
    }
    for (int k = 0; k < nb; k++) free(B[k].a); free(B);
}
static float (*XY)[6] = 0; static int capXY = 0;
static inline void pushxy(const float *x, const float *y) {
    if (nRT > capXY) { capXY = capXY ? capXY * 2 : 400000; if (capXY < nRT) capXY = nRT; XY = realloc(XY, sizeof(float) * 6 * capXY); }
    for (int k = 0; k < 3; k++) { XY[nRT-1][2*k] = x[k]; XY[nRT-1][2*k+1] = y[k]; }
}
// project all triangles of objects with want(alpha) into raster triangles
static void setup(const int *tri, const int *tobj, int nt, const obj_t *O, const cam_t *c, int mode) {   // mode 0 opaque, 1 see-through, 2 shadow map
    nRT = 0; v3 L = norm(V(c->light[0], c->light[1], c->light[2])), sx = norm(cross(fabsf(L.z) < .9f ? V(0,0,1) : V(1,0,0), L)), sy = cross(L, sx), lc = V(c->lc[0], c->lc[1], c->lc[2]);
    v3 E = V(c->eye[0], c->eye[1], c->eye[2]), Rr = V(c->right[0], c->right[1], c->right[2]), U = V(c->up[0], c->up[1], c->up[2]), F = V(c->fwd[0], c->fwd[1], c->fwd[2]);
    float s = mode == 2 ? SM / (2 * c->lr) : c->fx * SS;
    for (int i = 0; i < nt; i++) {
        const obj_t *o = O + tobj[i]; if (!o->visible) continue;
        if (mode == 0 && o->alpha < .999f) continue; if (mode == 1 && o->alpha >= .999f) continue; if (mode == 1 && o->alpha < .004f) continue; if (mode == 2 && (!o->shadow || o->alpha < .5f)) continue;
        v3 P[3]; for (int k = 0; k < 3; k++) P[k] = PW[tri[3*i+k]];
        float px[4], py[4], pw[4], b1[4], b2[4], cl[4]; int n = 3; float X[3], Y[3], Zc[3], C[3];
        for (int k = 0; k < 3; k++) {
            C[k] = c->plane[0]*P[k].x + c->plane[1]*P[k].y + c->plane[2]*P[k].z + c->plane[3];
            v3 d = mode == 2 ? sub(P[k], lc) : sub(P[k], E);
            if (mode == 2) { X[k] = dot(d, sx); Y[k] = dot(d, sy); Zc[k] = dot(d, L); } else { X[k] = dot(d, Rr); Y[k] = dot(d, U); Zc[k] = dot(d, F); }
        }
        if (o->clip && C[0] < 0 && C[1] < 0 && C[2] < 0) continue;
        int back;
        rt_t r; r.tri = i; r.obj = (int16_t)tobj[i]; r.clip = o->clip && (C[0] < 0 || C[1] < 0 || C[2] < 0);
        if (mode == 2 || c->ortho > 0) {
            float q = mode == 2 ? s : c->ortho * SS, ox = mode == 2 ? SM * .5f : c->cx * SS, oy = mode == 2 ? SM * .5f : c->cy * SS;
            for (int k = 0; k < 3; k++) { px[k] = ox + X[k] * q; py[k] = oy - Y[k] * q; pw[k] = mode == 2 ? Zc[k] : 1e4f - Zc[k]; b1[k] = k == 1; b2[k] = k == 2; cl[k] = C[k]; }
        } else {
            const float nz = 2.0f; int in = (Zc[0] > nz) + (Zc[1] > nz) + (Zc[2] > nz); if (!in) continue;
            float qx[4], qy[4], qz[4]; n = 0;
            for (int k = 0; k < 3; k++) {
                int j = (k + 1) % 3; float za = Zc[k], zb = Zc[j];
                if (za > nz) { qx[n] = X[k]; qy[n] = Y[k]; qz[n] = za; b1[n] = k == 1; b2[n] = k == 2; cl[n] = C[k]; n++; }
                if ((za > nz) != (zb > nz)) { float t = (nz - za) / (zb - za); qx[n] = X[k] + t * (X[j] - X[k]); qy[n] = Y[k] + t * (Y[j] - Y[k]); qz[n] = nz;
                    b1[n] = (k == 1) * (1 - t) + (j == 1) * t; b2[n] = (k == 2) * (1 - t) + (j == 2) * t; cl[n] = C[k] + t * (C[j] - C[k]); n++; }
            }
            for (int k = 0; k < n; k++) { float w = 1 / qz[k]; px[k] = c->cx * SS + qx[k] * w * s; py[k] = c->cy * SS - qy[k] * w * s; pw[k] = w; b1[k] *= w; b2[k] *= w; cl[k] *= w; }
        }
        for (int f = 0; f < n - 2; f++) {
            int id[3] = {0, f + 1, f + 2}; float x[3], y[3], w_[3], q1[3], q2[3], qc[3];
            for (int k = 0; k < 3; k++) { x[k] = px[id[k]]; y[k] = py[id[k]]; w_[k] = pw[id[k]]; q1[k] = b1[id[k]]; q2[k] = b2[id[k]]; qc[k] = cl[id[k]]; }
            float A = (x[1]-x[0])*(y[2]-y[0]) - (x[2]-x[0])*(y[1]-y[0]); if (fabsf(A) < 1e-7f) continue;
            float mx = mode == 2 ? SM : SW, my = mode == 2 ? SM : SH;
            if (fmaxf(x[0], fmaxf(x[1], x[2])) < 0 || fminf(x[0], fminf(x[1], x[2])) > mx || fmaxf(y[0], fmaxf(y[1], y[2])) < 0 || fminf(y[0], fminf(y[1], y[2])) > my) continue;
            back = A > 0; float d = 1 / A; r.back = (int8_t)back;
            if (o->clip && back && mode == 0 && c->ortho <= 0) for (int k = 0; k < 3; k++) { w_[k] *= 1.0004f; q1[k] *= 1.0004f; q2[k] *= 1.0004f; qc[k] *= 1.0004f; }     // a cut face wins over a touching part behind it
            solve3(x, y, w_, d, r.iw); solve3(x, y, q1, d, r.b1); solve3(x, y, q2, d, r.b2); solve3(x, y, qc, d, r.cl);
            push(&r); pushxy(x, y);
        }
    }
}
static inline float hash(int x, int y) { uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffff) / 65536.0f; }
static v3 env(v3 r, float rough) {                 // studio: soft box overhead, two strips, grey room
    float w = .05f + rough * .55f, up = r.z * .5f + .5f;
    float g = .16f + .30f * up;
    float box = smooth(.80f - w, .80f + w, r.z) * 1.9f;
    float a = atan2f(r.y, r.x), st1 = (1 - smooth(.22f - w * .3f, .22f + w * .9f, fabsf(a + .9f))) * (1 - smooth(.55f, .75f + w, fabsf(r.z - .15f))) * 1.7f;
    float a2 = fabsf(fabsf(a) - 2.5f), st2 = (1 - smooth(.18f - w * .3f, .18f + w * .9f, a2)) * (1 - smooth(.5f, .7f + w, fabsf(r.z - .1f))) * 1.0f;
    float s = g + box + st1 + st2; return V(s * .99f, s, s * 1.03f);
}
static v3 bgcol(const cam_t *c, float yy) { float t = clampf(yy, 0, 1); t = t * t * (3 - 2 * t); return V(c->bg0[0]*(1-t)+c->bg1[0]*t, c->bg0[1]*(1-t)+c->bg1[1]*t, c->bg0[2]*(1-t)+c->bg1[2]*t); }

typedef struct { v3 p, n; int obj; int cap; float dist; } hit_t;
static inline int fetch(const rt_t *t, const int *tri, float X, float Y, const cam_t *c, hit_t *h) {
    float iw = t->iw[0]*X + t->iw[1]*Y + t->iw[2], b1 = t->b1[0]*X + t->b1[1]*Y + t->b1[2], b2 = t->b2[0]*X + t->b2[1]*Y + t->b2[2];
    if (c->ortho <= 0) { b1 /= iw; b2 /= iw; } b1 = clampf(b1, -.2f, 1.2f); b2 = clampf(b2, -.2f, 1.2f); float b0 = 1 - b1 - b2;
    const int *q = tri + 3 * t->tri; h->p = add(add(mul(PW[q[0]], b0), mul(PW[q[1]], b1)), mul(PW[q[2]], b2)); h->n = norm(add(add(mul(NW[q[0]], b0), mul(NW[q[1]], b1)), mul(NW[q[2]], b2)));
    h->obj = t->obj; h->cap = 0; return 1;
}
static float shadow(const cam_t *c, v3 p, v3 n, v3 L, v3 sx, v3 sy, int x, int y) {
    v3 lc = V(c->lc[0], c->lc[1], c->lc[2]); float s = SM / (2 * c->lr); p = add(p, mul(n, 1.2f / s + .12f)); v3 d = sub(p, lc);
    float u = SM * .5f + dot(d, sx) * s, v = SM * .5f - dot(d, sy) * s, z = dot(d, L) + .8f / s + .05f; if (u < 4 || v < 4 || u > SM - 5 || v > SM - 5) return 1;
    float ang = 6.2831853f * hash(x & 7, y & 7), ca = cosf(ang), sa = sinf(ang), R = c->lr * .006f * s; if (R < 1.5f) R = 1.5f; if (R > 14) R = 14;
    static const float PX[8] = {.1f, -.35f, .55f, -.2f, .75f, -.8f, .05f, .5f}, PY[8] = {-.15f, .3f, .25f, -.6f, -.45f, -.15f, .85f, -.85f};
    float l = 0; for (int k = 0; k < 8; k++) { float a = (PX[k]*ca - PY[k]*sa) * R, b = (PX[k]*sa + PY[k]*ca) * R; int iu = (int)(u + a), iv = (int)(v + b); iu = iu < 0 ? 0 : iu >= SM ? SM-1 : iu; iv = iv < 0 ? 0 : iv >= SM ? SM-1 : iv; l += SMAP[(size_t)iv * SM + iu] < z + R * .35f / s; }
    return l / 8;
}
static v3 shade(const cam_t *c, const obj_t *o, hit_t *h, v3 Vd, v3 L, float sh, float ao) {
    v3 n = h->n; if (dot(n, Vd) < 0) n = mul(n, -1);
    v3 col = V(o->col[0], o->col[1], o->col[2]); float nl = clampf(dot(n, L), 0, 1), nv = clampf(dot(n, Vd), .02f, 1);
    if (h->cap) { col = V(col.x*(1-c->capmix)+c->capcol[0]*c->capmix, col.y*(1-c->capmix)+c->capcol[1]*c->capmix, col.z*(1-c->capmix)+c->capcol[2]*c->capmix); return mul(col, .92f); }
    v3 r = sub(mul(n, 2 * dot(n, Vd)), Vd), hv = norm(add(L, Vd)); float nh = clampf(dot(n, hv), 0, 1), a = o->rough * o->rough, d2 = nh*nh*(a*a-1)+1, D = a*a/(3.1416f*d2*d2+1e-6f), k = a * .5f + .05f, G = 1 / ((nl*(1-k)+k)*(nv*(1-k)+k)) * .25f;
    float fr = powf(1 - nv, 5), sp = D * G * nl * sh; if (sp > 6) sp = 6;
    v3 e = env(r, o->rough); float amb = c->amb * (.62f + .38f * n.z) + c->amb * .12f * clampf(-n.y, 0, 1); float so = ao * .6f + .4f * ao * ao;
    if (o->metal > .5f) {
        v3 F = add(col, mul(sub(V(1,1,1), col), fr)); v3 q = mul(mulv(F, e), so * (.55f + .45f * sh)); return add(q, mul(F, sp * c->key * .9f + nl * sh * c->key * .10f));
    }
    float F = o->edge <= 0 ? 0 : .04f + .96f * fr * (1 - o->rough * .8f); v3 dif = mul(col, (nl * sh * c->key + amb * ao) ); 
    v3 bounce = mul(mulv(col, V(1.f,.97f,.93f)), clampf(-n.z, 0, 1) * .10f * c->amb * ao);
    dif = add(dif, bounce); return add(add(dif, mul(col, o->emis)), add(mul(e, F * so * .75f), mul(V(1,1,1), .04f * sp * c->key)));
}
static inline float tone(float x) { x *= .80f; float y = (x * (2.51f * x + .03f)) / (x * (2.43f * x + .59f) + .14f); float z = x; return clampf(z < .5f ? .45f * y + .55f * z : .45f * y + .55f * (.5f + (1 - expf(-(z - .5f) * 1.9f)) * .5f), 0, 1); }   // gentle film curve
void render(const float *pos, const float *nor, const int *vobj, int nv, const int *tri, const int *tobj, int nt, const obj_t *O, const cam_t *c, const float *bA, const float *bB, uint8_t *out) {
    if (nv > capV) { capV = nv; PW = realloc(PW, sizeof(v3) * nv); NW = realloc(NW, sizeof(v3) * nv); }
    #pragma omp parallel for
    for (int i = 0; i < nv; i++) {
        const obj_t *o = O + vobj[i]; if (!o->visible) continue; const float *m = o->m; v3 p = V(pos[3*i], pos[3*i+1], pos[3*i+2]), n = V(nor[3*i], nor[3*i+1], nor[3*i+2]);
        if (o->bend) { const float *T = o->bend == 1 ? bA : bB; float w = bend(T, c->bx0, c->bdx, c->bn, p.x), w2 = bend(T, c->bx0, c->bdx, c->bn, p.x + 1); p.z += w; n = norm(V(n.x - (w2 - w) * n.z, n.y, n.z)); }
        PW[i] = V(m[0]*p.x+m[1]*p.y+m[2]*p.z+m[3], m[4]*p.x+m[5]*p.y+m[6]*p.z+m[7], m[8]*p.x+m[9]*p.y+m[10]*p.z+m[11]);
        NW[i] = V(m[0]*n.x+m[1]*n.y+m[2]*n.z, m[4]*n.x+m[5]*n.y+m[6]*n.z, m[8]*n.x+m[9]*n.y+m[10]*n.z);
    }
    v3 L = norm(V(c->light[0], c->light[1], c->light[2])), sx = norm(cross(fabsf(L.z) < .9f ? V(0,0,1) : V(1,0,0), L)), sy = cross(L, sx);
    v3 E = V(c->eye[0], c->eye[1], c->eye[2]), Rr = V(c->right[0], c->right[1], c->right[2]), U = V(c->up[0], c->up[1], c->up[2]), F = V(c->fwd[0], c->fwd[1], c->fwd[2]);
    #pragma omp parallel for
    for (size_t i = 0; i < (size_t)SM * SM; i++) SMAP[i] = -1e9f;
    setup(tri, tobj, nt, O, c, 2); raster(RT, (const float (*)[6])XY, nRT, SMAP, 0, SM, SM, 96);
    #pragma omp parallel for
    for (size_t i = 0; i < (size_t)SW * SH; i++) { Z[i] = 0; ID[i] = -1; }
    setup(tri, tobj, nt, O, c, 0); raster(RT, (const float (*)[6])XY, nRT, Z, ID, SW, SH, 64);
    v3 pl = V(c->plane[0], c->plane[1], c->plane[2]);
    #define RAY(X, Y) (c->ortho > 0 ? F : norm(add(F, add(mul(Rr, ((X) / SS - c->cx) / c->fx), mul(U, -((Y) / SS - c->cy) / c->fx)))))
    #define DEPTH(iw) (c->ortho > 0 ? 1e4f - (iw) : 1 / (iw))
    #define ISCAP(t) (O[(t)->obj].clip && (t)->back)
    // ambient occlusion at output resolution
    float ACS[16][10][3]; for (int q = 0; q < 16; q++) for (int k = 0; k < 10; k++) { float ph = 6.2831853f * q / 16.0f + 2.399963f * k, u = (k + .5f) / 10, ct = sqrtf(1 - .9f * ((k * 7) % 10 + .5f) / 10), stt = sqrtf(1 - ct * ct), rr = c->ao_r * (.08f + .92f * u * u); ACS[q][k][0] = stt * cosf(ph) * rr; ACS[q][k][1] = stt * sinf(ph) * rr; ACS[q][k][2] = ct * rr; }
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        int X = x * SS, Y = y * SS, i = ID[(size_t)Y * SW + X]; AO[(size_t)y * W + x] = 1; if (i < 0 || ISCAP(RT + i)) continue;
        hit_t h; fetch(RT + i, tri, X + .5f, Y + .5f, c, &h); v3 vd = mul(RAY(X + .5f, Y + .5f), -1), n = h.n; if (dot(n, vd) < 0) n = mul(n, -1);
        v3 t1 = norm(cross(fabsf(n.x) > .8f ? V(0,1,0) : V(1,0,0), n)), t2 = cross(n, t1); float occ = 0; const float (*AT)[3] = ACS[(x & 3) * 4 + (y & 3)]; h.p = add(h.p, mul(n, .02f * c->ao_r));
        for (int k = 0; k < 10; k++) {
            v3 q = add(h.p, add(add(mul(t1, AT[k][0]), mul(t2, AT[k][1])), mul(n, AT[k][2]))), d = sub(q, E); float zz = dot(d, F), sxx, syy;
            if (c->ortho > 0) { sxx = c->cx + dot(d, Rr) * c->ortho; syy = c->cy - dot(d, U) * c->ortho; } else { if (zz < 1) continue; sxx = c->cx + dot(d, Rr) / zz * c->fx; syy = c->cy - dot(d, U) / zz * c->fx; }
            int a = (int)(sxx * SS), b = (int)(syy * SS); if (a < 0 || b < 0 || a >= SW || b >= SH) continue; float w = Z[(size_t)b * SW + a]; if (ID[(size_t)b * SW + a] < 0) continue;
            const rt_t *to = RT + ID[(size_t)b * SW + a]; if (ISCAP(to) || (to->obj == h.obj && h.obj == c->floor_obj)) continue;
            float dz = zz - DEPTH(w); if (dz > .015f * c->ao_r) occ += 1 / (1 + (dz / c->ao_r) * (dz / c->ao_r) * 1.5f) ;
        }
        AO[(size_t)y * W + x] = clampf(1 - c->ao_s * occ / 10, 0, 1);
    }
    for (int pass = 0; pass < 1; pass++) {
        #pragma omp parallel for
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
            int i0 = ID[(size_t)y * SS * SW + x * SS]; float z0 = Z[(size_t)y * SS * SW + x * SS], s = 0, w = 0; if (i0 < 0) { AO2[(size_t)y * W + x] = 1; continue; } float d0 = DEPTH(z0);
            for (int b = -2; b < 2; b++) for (int a = -2; a < 2; a++) { int xx = x + a, yy = y + b; if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue; int i1 = ID[(size_t)yy * SS * SW + xx * SS]; if (i1 < 0) continue;
                float d1 = DEPTH(Z[(size_t)yy * SS * SW + xx * SS]); if (fabsf(d1 - d0) > c->ao_r * .35f) continue; s += AO[(size_t)yy * W + xx]; w += 1; }
            AO2[(size_t)y * W + x] = w > 0 ? s / w : AO[(size_t)y * W + x];
        }
    }
    v3 foc = V(c->focus[0], c->focus[1], c->focus[2]);
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        v3 sum = V(0, 0, 0); float ao = AO2[(size_t)y * W + x]; v3 bg = bgcol(c, (y + .5f) / H); int uni = 0;
        if (x > 0 && y > 0 && x < W - 1 && y < H - 1) {      // same smooth surface over the pixel and its border: one sample is enough
            const int *g = ID + (size_t)(y * SS) * SW + x * SS; int a = g[0]; static const int OFF[11][2] = {{1,0},{0,1},{1,1},{-1,0},{-1,1},{2,0},{2,1},{0,-1},{1,-1},{0,2},{1,2}}; uni = 1; hit_t h0; int have = 0;
            for (int k = 0; k < 11 && uni; k++) { int b = g[OFF[k][0] + OFF[k][1] * SW]; if (b == a) continue; if (a < 0 || b < 0 || RT[a].obj != RT[b].obj || ISCAP(RT + a) != ISCAP(RT + b)) { uni = 0; break; }
                if (ISCAP(RT + a)) continue; if (!have) { fetch(RT + a, tri, x * SS + .5f, y * SS + .5f, c, &h0); have = 1; } hit_t h1; int X1 = x * SS + OFF[k][0], Y1 = y * SS + OFF[k][1]; fetch(RT + b, tri, X1 + .5f, Y1 + .5f, c, &h1);
                float d0 = DEPTH(Z[(size_t)(y * SS) * SW + x * SS]), d1 = DEPTH(Z[(size_t)Y1 * SW + X1]); if (dot(h0.n, h1.n) < .985f || fabsf(d1 - d0) > .006f * d0) uni = 0; }
        }
        if (uni) {
            int X = x * SS, Y = y * SS; size_t q = (size_t)Y * SW + X; int i = ID[q]; v3 col = bg;
            if (i >= 0) {
                const rt_t *t = RT + i; hit_t h; fetch(t, tri, X + .5f, Y + .5f, c, &h); const obj_t *o = O + h.obj; v3 vd = mul(RAY(X + .5f, Y + .5f), -1); if (ISCAP(t)) h.cap = 1;
                float sh = 1; if (!h.cap) { v3 n = h.n; if (dot(n, vd) < 0) n = mul(n, -1); if (dot(n, L) > 0) sh = .5f * (shadow(c, h.p, n, L, sx, sy, X, Y) + shadow(c, h.p, n, L, sx, sy, X + 5, Y + 3)); }
                col = shade(c, o, &h, vd, L, sh, ao);
                if (h.obj == c->floor_obj) { v3 d = sub(h.p, foc); float r = sqrtf(d.x*d.x + d.y*d.y), f = smooth(c->floorfade * .35f, c->floorfade, r); col = add(mul(col, 1 - f), mul(bg, f)); }
                else if (c->fog1 > 0) { float dd = DEPTH(Z[q]), f = smooth(c->fog0, c->fog1, dd); col = add(mul(col, 1 - f), mul(bg, f)); }
            }
            float *a = ACC + 3 * ((size_t)y * W + x); a[0] = col.x; a[1] = col.y; a[2] = col.z; continue;
        }
        for (int sy_ = 0; sy_ < SS; sy_++) for (int sx_ = 0; sx_ < SS; sx_++) {
            int X = x * SS + sx_, Y = y * SS + sy_; size_t q = (size_t)Y * SW + X; int i = ID[q]; if (i < 0) { sum = add(sum, bg); continue; }
            const rt_t *t = RT + i; hit_t h; fetch(t, tri, X + .5f, Y + .5f, c, &h); const obj_t *o = O + h.obj; v3 ray = RAY(X + .5f, Y + .5f), vd = mul(ray, -1); if (ISCAP(t)) h.cap = 1;
            float sh = 1; if (!h.cap) { v3 n = h.n; if (dot(n, vd) < 0) n = mul(n, -1); if (dot(n, L) > 0) sh = shadow(c, h.p, n, L, sx, sy, X, Y); }
            v3 col = shade(c, o, &h, vd, L, sh, ao);
            if (o->edge > 0 || h.cap) {                      // thin drawn edges: another part, a crease or a step beside this sample
                float e = 0; float d0 = DEPTH(Z[q]); int st = 1;
                for (int k = 0; k < 4; k++) { int xx = X + (k == 0 ? st : k == 1 ? -st : 0), yy = Y + (k == 2 ? st : k == 3 ? -st : 0); if (xx < 0 || yy < 0 || xx >= SW || yy >= SH) continue; size_t q1 = (size_t)yy * SW + xx; int j = ID[q1];
                    if (j == i) continue; if (j < 0) { e = 1; continue; } const rt_t *t1 = RT + j; int cap1 = ISCAP(t1);
                    if (t1->obj != t->obj || cap1 != h.cap) { float d1 = DEPTH(Z[q1]); if (d1 > d0 - .02f * d0 * .1f) e = 1; continue; } if (h.cap) continue;
                    hit_t h1; fetch(t1, tri, xx + .5f, yy + .5f, c, &h1); if (dot(h1.n, h.n) < .80f) e = fmaxf(e, .8f); else if (fabsf(DEPTH(Z[q1]) - d0) > .012f * d0) e = 1; }
                col = mul(col, 1 - e * c->edge_w * (h.cap ? 1 : o->edge));
            }
            if (h.obj == c->floor_obj) { v3 d = sub(h.p, foc); float r = sqrtf(d.x*d.x + d.y*d.y), f = smooth(c->floorfade * .35f, c->floorfade, r); col = add(mul(col, 1 - f), mul(bg, f)); }
            else if (c->fog1 > 0) { float dd = DEPTH(Z[q]), f = smooth(c->fog0, c->fog1, dd); col = add(mul(col, 1 - f), mul(bg, f)); }
            sum = add(sum, col);
        }
        float *a = ACC + 3 * ((size_t)y * W + x); a[0] = sum.x * .25f; a[1] = sum.y * .25f; a[2] = sum.z * .25f;
    }
    int any = 0; for (int i = 0; i < nt; i++) { const obj_t *o = O + tobj[i]; if (o->visible && o->alpha < .999f && o->alpha >= .004f) { any = 1; break; } }
    if (any) {                                                // nearest see-through surface over the picture
        static float *Z2 = 0; static int *I2 = 0; static size_t cz = 0; if (cz < (size_t)SW * SH) { cz = (size_t)SW * SH; Z2 = realloc(Z2, 4 * cz); I2 = realloc(I2, 4 * cz); }
        memcpy(Z2, Z, (size_t)SW * SH * 4); 
        #pragma omp parallel for
        for (size_t i = 0; i < (size_t)SW * SH; i++) I2[i] = -1;
        setup(tri, tobj, nt, O, c, 1); raster(RT, (const float (*)[6])XY, nRT, Z2, I2, SW, SH, 64);
        #pragma omp parallel for schedule(dynamic, 8)
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) for (int sy_ = 0; sy_ < SS; sy_++) for (int sx_ = 0; sx_ < SS; sx_++) {
            int X = x * SS + sx_, Y = y * SS + sy_; size_t q = (size_t)Y * SW + X; int i = I2[q]; if (i < 0) continue; const rt_t *t = RT + i; hit_t h; fetch(t, tri, X + .5f, Y + .5f, c, &h); const obj_t *o = O + h.obj;
            v3 vd = mul(RAY(X + .5f, Y + .5f), -1); float nv = fabsf(dot(h.n, vd)), al = clampf(o->alpha + (1 - o->alpha) * .55f * powf(1 - nv, 3), 0, 1); al *= smooth(0, .12f, o->alpha);
            int e = 0; for (int k = 0; k < 4 && !e; k++) { int xx = X + (k == 0) - (k == 1), yy = Y + (k == 2) - (k == 3); if (xx < 0 || yy < 0 || xx >= SW || yy >= SH) continue; int j = I2[(size_t)yy * SW + xx]; if (j == i) continue; if (j < 0 || RT[j].obj != t->obj) e = 1; else { hit_t h1; fetch(RT + j, tri, xx + .5f, yy + .5f, c, &h1); if (dot(h1.n, h.n) < .8f) e = 1; } }
            if (e) al = clampf(al + .35f * smooth(0, .12f, o->alpha), 0, 1);
            v3 col = shade(c, o, &h, vd, L, 1, 1); if (e) col = mul(col, .75f); float *a = ACC + 3 * ((size_t)y * W + x); al *= .25f;
            a[0] += (col.x - a[0]) * al; a[1] += (col.y - a[1]) * al; a[2] += (col.z - a[2]) * al;
        }
    }
    #pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) for (int k = 0; k < 3; k++) out[3 * ((size_t)y * W + x) + 2 - k] = LUT[(int)clampf(tone(ACC[3 * ((size_t)y * W + x) + k]) * 4096 + (hash(x * 3 + k, y) - .5f) * 34 * (.15f + ACC[3 * ((size_t)y * W + x) + k]), 0, 4096)];
}
