# Image to ASCII

<p align="center">
  <strong>Transform any image into detailed, colored ASCII art directly in your terminal.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Pillow-Image%20Processing-yellow" alt="Pillow">
  <img src="https://img.shields.io/badge/NumPy-Numerical%20Computing-blue?logo=numpy&logoColor=white" alt="NumPy">
</p>

## Overview

**Image to ASCII** is a lightweight Python utility that converts images into high-quality ASCII art and displays the result directly in your terminal.

It uses Pillow for image processing and NumPy for efficient pixel manipulation, with support for true-color ANSI output, configurable character ramps, aspect-ratio preservation, and optional Floyd–Steinberg dithering.

Whether you're converting photographs, digital artwork, wallpapers, or illustrations, the goal is to preserve as much visual detail as possible within the limitations of terminal characters.

## Features

- **True-Color ASCII:** Preserves the original image colors using 24-bit ANSI terminal colors.
- **Detailed Character Mapping:** Maps image luminance to a customizable gradient of ASCII characters.
- **Floyd–Steinberg Dithering:** Reduces tonal banding and helps preserve visual details.
- **Aspect-Ratio Preservation:** Automatically adjusts dimensions to prevent image distortion.
- **High-Quality Resampling:** Uses Pillow's BOX resampling for better image reduction.
- **Image Adjustments:** Customize brightness and contrast.
- **Custom Character Ramps:** Choose your own characters and control their density.
- **Transparency Support:** Composite transparent images against a configurable background.
- **Automatic Terminal Sizing:** Adapts output dimensions to your terminal.
- **Static Output:** No animation, no unnecessary effects, just ASCII art.

## Preview


<table>
  <tr>
    <td align="center">
      <img src="image.webp" width="100%">
      <br>
      <strong>Main image</strong>
    </td>
    <td align="center">
      <img src="preview.png" width="100%">
      <br>
      <strong>Default</strong>
    </td>
    <td align="center">
      <img src="preview1.png" width="100%">
      <br>
      <strong>Contrast 0.8 Brightness 2</strong>
    </td>
  </tr>
</table>

## Installation & Setup




1. Clone the repository
```bash
git clone https://github.com/Obsidian2400/image_to_ascii
cd image_to_ascii
```
2. Install dependencie
```bash
pip install -r requirements.txt
```
3. Add your image: 
Place the image you want to convert inside the project directory.

4. Run the script
```bash 
python image_to_ascii.py <IMAGE>
```
### Requirements

- Python 3.10+
- Pillow
- NumPy
- A terminal with ANSI color support (optional, for colored output)

## Usage
The program automatically detects your terminal dimensions and adjusts the output accordingly.

### Examples
```bash
# Basic usage:
python image_to_ascii.py image.webp

# Increase output resolution:
python image_to_ascii.py image.webp --width 150

# Use dithering for additional tonal detail:
python image_to_ascii.py image.webp --width 150 --dither

# Generate monochrome ASCII:
python image_to_ascii.py image.webp --no-color

# Increase contrast:
python image_to_ascii.py image.webp --contrast 1.3

# Adjust brightness:
python image_to_ascii.py image.webp --brightness 1.2

# Customize the character ramp:
python image_to_ascii.py image.webp --ramp ' .:-=+*#%@'

# Change the transparent-image background:
python image_to_ascii.py image.webp --background 1e1e2e
```
## Command-Line Arguments

| Argument         | Default         | Description                             |
| ---------------- | --------------- | --------------------------------------- |
| `image`          | Required        | Input image path                        |
| `--width`, `-W`  | Terminal width  | Maximum output columns                  |
| `--height`, `-H` | Terminal height | Maximum output rows                     |
| `--char-aspect`  | `0.50`          | Character cell width-to-height ratio    |
| `--ramp`         | Built-in ramp   | Custom brightness character gradient    |
| `--contrast`     | `1.0`           | Adjust output contrast                  |
| `--brightness`   | `1.0`           | Adjust output brightness                |
| `--dither`       | Disabled        | Enable Floyd–Steinberg dithering        |
| `--color`        | Automatic       | Force 24-bit color output               |
| `--no-color`     | Disabled        | Disable terminal colors                 |
| `--background`   | `000000`        | Background color for transparent images |

## How It Works

The conversion process consists of several steps:

1. **Image Loading:** Pillow opens the image, corrects its EXIF orientation, and handles transparency.
2. **Resizing:** The image is resized to fit the terminal while preserving its aspect ratio.
3. **Luminance Calculation:** Each pixel's perceived brightness is calculated using weighted RGB components.
4. **Character Mapping:** Brightness values are mapped to characters from the selected character ramp.
5. **Dithering (Optional):** Floyd–Steinberg error diffusion helps represent additional tonal detail.
6. **Color Rendering:** Original RGB values are converted into 24-bit ANSI escape sequences.
7. **Terminal Output:** The resulting ASCII image is printed directly to the terminal.

## Supported Image Formats
Supports image formats handled by Pillow, including:

- PNG
- JPEG / JPG
- WEBP
- GIF
- BMP
- TIFF

>[!NOTE]
> For animated image formats such as GIF and WebP, the first frame is processed.

