import re
def parse(s):
    tok=re.compile(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+')
    st=[[]]
    for t in tok.findall(s):
        if t=='(':st.append([])
        elif t==')':
            x=st.pop();st[-1].append(x)
        else:
            st[-1].append(t[1:-1] if t[0]=='"' else t)
    return st[0][0]
