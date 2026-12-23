const T={how:["how it works","Interactive 3D page of a hand tool that pushes a small memory card onto its connector between two circuit boards. Seven animated steps show the thread, the bars, the force limit and how a card goes on and off. Drag to turn, step with the buttons, look through the tool, see the parts list."],asm:["assembly","Interactive 3D assembly guide of a hand tool that installs memory cards in an electronics crate. Seven animated steps with labelled parts and screws, an exploded view with a slider, and a parts list. Drag to turn, step with the buttons."]};
export const page=(P,V,font,data,js)=>`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>SRAM card tool, version ${V}: ${T[P][0]}</title>
<meta name="claude:search" content="${T[P][1]}">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
${font}
:root{--ink:#14191c;--mute:#465055;--line:rgba(20,28,32,.26);--sheet:rgba(244,246,246,.9);--hair:rgba(20,28,32,.13);--act:#14191c;--onact:#f4f6f6;--dot:#e2520a;--red:#b3201b;color-scheme:light}
*{box-sizing:border-box}html,body{margin:0;height:100%;overflow:hidden;background:#d5dadb;color:var(--ink);font:500 15px/1.35 "Barlow Semi Condensed","DIN Alternate","Arial Narrow",Arial,sans-serif}
button{font:inherit;color:inherit;background:none;border:0;cursor:pointer;padding:0}button:focus-visible,input:focus-visible{outline:2px solid var(--act);outline-offset:2px}button:disabled{opacity:.38;cursor:default}
#c{position:fixed;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab}#c:active{cursor:grabbing}
#top{position:fixed;left:20px;right:20px;top:16px;display:flex;gap:10px;align-items:flex-start;pointer-events:none;z-index:5}#top>*{pointer-events:auto}
.grp{display:flex;border:1px solid var(--line);background:var(--sheet)}.grp button{padding:7px 13px 8px;line-height:1.15;border-left:1px solid var(--hair);white-space:nowrap}.grp button:first-child{border-left:0}.grp button[aria-pressed=true]{background:var(--act);color:var(--onact)}.grp button:hover:not([aria-pressed=true]):not(:disabled){background:var(--hair)}
#right{margin-left:auto}
#card{position:fixed;left:20px;bottom:20px;width:min(430px,calc(100% - 40px));background:var(--sheet);border:1px solid var(--line);padding:16px 18px 14px;z-index:2}
#ti{font-size:27px;line-height:1.06;font-weight:600;letter-spacing:-.008em;margin:0 0 8px;text-wrap:balance}#tx{font-size:16.5px;line-height:1.42;font-weight:400;margin:0;text-wrap:pretty}
#hw{margin:10px 0 0;padding:0;list-style:none;display:flex;flex-wrap:wrap;gap:5px}#hw:empty{display:none}#hw li{line-height:1.1;border:1px solid var(--line);padding:4px 8px 5px}
#read{margin:10px 0 0;font-size:17px;font-weight:600;font-variant-numeric:tabular-nums;min-height:23px}
#nav{display:flex;align-items:center;gap:8px;margin-top:13px}#nav button{border:1px solid var(--line);padding:7px 14px 8px;line-height:1.15}#nav button.p{background:var(--act);color:var(--onact);border-color:var(--act)}#nav #pl{width:68px}
input[type=range]{appearance:none;-webkit-appearance:none;flex:1;min-width:60px;height:22px;background:none;margin:0;cursor:pointer}input[type=range]::-webkit-slider-runnable-track{height:1px;background:var(--ink)}input[type=range]::-moz-range-track{height:1px;background:var(--ink)}input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:11px;height:20px;margin-top:-9.5px;background:var(--act);border:0;border-radius:1px}input[type=range]::-moz-range-thumb{width:11px;height:20px;background:var(--act);border:0;border-radius:1px}
#ov{position:fixed;inset:0;width:100%;height:100%;pointer-events:none}#ov line{stroke:var(--ink);stroke-width:1}#ov circle{fill:var(--dot)}#ov line.r{stroke:var(--red)}#ov circle.r{fill:var(--red)}
.lb{position:fixed;left:0;top:0;background:rgba(246,248,248,.92);border:1px solid var(--line);padding:3px 9px 4px;font-size:16px;line-height:1.2;font-weight:600;white-space:nowrap;pointer-events:none}.lb.r{color:var(--red);border-color:var(--red)}
#hint{position:fixed;right:20px;bottom:18px;color:var(--mute);font-size:14px}body.sk #hint{color:#c4d3e6}body.sk #ov line{stroke:#cfe2f5}
#bom{position:fixed;inset:0;background:#eef1f1;display:none;overflow:auto;padding:76px 24px 32px;z-index:4}#bom.on{display:block}#bom h2{font-size:27px;font-weight:600;margin:0 0 12px}#bom table{border-collapse:collapse;width:min(1180px,100%)}#bom th,#bom td{text-align:left;padding:7px 14px 8px 0;line-height:1.32;border-bottom:1px solid var(--hair);vertical-align:top;font-weight:400}#bom th{font-weight:600;border-color:var(--ink)}#bom td:nth-child(2){text-align:right;font-variant-numeric:tabular-nums}#bom td:first-child{font-weight:600}
#load{position:fixed;inset:0;display:grid;place-items:center;background:#dfe2e3;font-size:18px;z-index:9;text-align:center;padding:30px}
#wipe{position:fixed;left:-1px;top:0;bottom:0;width:2px;background:#eaf5ff;box-shadow:0 0 14px rgba(150,205,255,.9);display:none;pointer-events:none;z-index:1}
@media(max-width:1180px){#fs{display:none}#top{flex-wrap:wrap}}
@media(max-width:899px){#top{left:12px;right:12px;top:10px;gap:7px}#steps{overflow-x:auto;max-width:100%;scrollbar-width:none}#hint{display:none}#card{left:12px;bottom:12px;width:calc(100% - 24px);padding:12px 14px 12px}#ti{font-size:22px}#tx{font-size:15px}.lb{font-size:14px;padding:2px 6px 3px}#right{margin:0}}
</style></head><body>
<canvas id="c" aria-label="3D model. Drag to turn, scroll to zoom, right-drag to move."></canvas><svg id="ov" aria-hidden="true"></svg><div id="labs" aria-hidden="true"></div><div id="wipe"></div>
<div id="top"><div class="grp" id="steps" role="group" aria-label="Steps"></div><div class="grp" id="right"><button id="sk" aria-pressed="false">Skeleton</button><button id="pt" aria-pressed="false">Parts list</button><button id="fs">Full screen</button></div></div>
<div id="card"><h1 id="ti"></h1><p id="tx"></p><ul id="hw"></ul><p id="read"></p>
<div id="nav"><button id="pv" aria-label="Previous step">Back</button><button id="pl">Pause</button><input id="bar" type="range" min="0" max="1000" value="0" aria-label="Position in this step"><button id="nx" class="p">Next</button></div></div>
<div id="bom"><h2>Parts of one tool</h2></div><div id="hint">Drag to turn, scroll to zoom, right-drag to move, arrow keys to step</div><div id="load">Loading the 3D model</div>
${data}
<script>${js}</script></body></html>`;
