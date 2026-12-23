import fs from "fs";
export const deck=(V,data,js)=>`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>SRAM card installation tool, version ${V}: slides</title>
<meta name="claude:search" content="Slide deck about a hand tool that installs memory cards in an electronics crate. Most slides hold a live 3D animation: how the squeeze closes the jaw, how the steel bars are made, how a card goes on and off in the crate, and a slide with the dimensions. Arrow keys change slides, drag turns the model.">
<meta name="viewport" content="width=device-width,initial-scale=1"><style>${fs.readFileSync("assets/deck.css","utf8")}</style></head><body>
<div id="stage"></div><div id="nav"><button id="pv" title="Previous slide (left arrow)">&#9664;</button><span id="ct"></span><button id="nx" title="Next slide (right arrow)">&#9654;</button><button id="fs" title="Full screen (F)">Full screen</button></div><div id="load">Loading the slides</div>
${data}
<script>${js}</script></body></html>`;
