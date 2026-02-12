# desmos-art

Command-line tool to convert anime-style SVGs or raster silhouettes into a
compact set of Desmos expressions that render a clean black-and-white lineart.

## Setup

Install required Python dependencies:

```bash
uv sync
```

## Usage

### Preprocess

- A bitmap image. Put it in the `data/` directory. For best results, use a clean silhouette (black on white). For example, `data/luluka.png` is a good test case.
- Get the skeletonized version of the image:

  ```bash
  uv run src/desmos_art/preprocess.py -i ./data/luluka.png -o ./data/luluka_skeleton.png
  ```

- Turn png to svg:
Visit [website](https://convertio.co/) or use command line tool `vtracer`(not recommended):

  ```bash
  vtracer --input data/luluka_skeleton.png --output data/luluka_skeleton.svg --mode spline --filter_speckle 10
  ```

### Convert to Desmos Expressions

- Run the main CLI tool:

  ```bash
  uv run src/desmos_art/cli.py --input data/luluka_banana_skeleton.svg --output output.js
  ```

- This will generate `output.js` containing Desmos expressions that can be injected into the Desmos graphing calculator.
- Open Desmos, open the browser console, and paste the contents of `output.js` to see the rendered lineart.
