# How the painting is made

1. `crane.html` models a sarus crane from bones and individual feathers in Three.js. `render-crane.mjs` films one wingbeat, 36 frames, as data: tone in red, material in green.
2. `paint.py` composes the scene on a 223 x 75 grid. It measures the ink of each Vietnamese letter in 2 x 4 zones, then gives every cell the letter whose shape fits best. That is why edges stay sharp.
3. The frames become rows of real `<text>` in one SVG, played by CSS keyframes. There are no scripts and no bitmaps, and it holds still under `prefers-reduced-motion`.

`frieze.py` draws the band of Lạc birds.

```bash
npm i three playwright @fontsource/phudu @fontsource/jetbrains-mono
pip install numpy scipy pillow fonttools brotli contourpy
node render-crane.mjs node_modules/three frames
python paint.py frames node_modules/@fontsource ../assets
python frieze.py ../assets
```

Type: [Phudu](https://fonts.google.com/specimen/Phudu), inspired by Vietnamese hand-lettered signs, and [JetBrains Mono](https://www.jetbrains.com/lp/mono/). Both are under the SIL Open Font License.
