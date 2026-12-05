# MiLaS — Milanković Lab for Solar Insolation

*Explore Earth's orbit, seasons, and solar insolation.*

MiLaS is an interactive scientific desktop application for exploring how Earth's
orbital configuration affects the seasonal and geographical distribution of
incoming solar radiation. Designed for students, educators, and science
enthusiasts, it helps make the Milanković cycles and their astronomical
influence on Earth's climate more intuitive.

**[Download MiLaS](https://github.com/waldhengst/MiLaS/releases)**

## Features

- Explore eccentricity, obliquity, and precession using two independently
  adjustable orbital configurations.
- Compare Earth's orbit, axial orientation, and the positions of solstices,
  equinoxes, perihelion, and aphelion.
- Explore instantaneous insolation differences at the summer and winter
  solstices on synchronized, rotatable Earth globes.
- Compare orbital parameters and Earth–Sun distances at both solstices.
- Investigate annual mean insolation as a function of latitude.
- Isolate individual orbital effects with quick comparison presets.

## Download and Getting Started

Download the appropriate standalone archive from
[GitHub Releases](https://github.com/waldhengst/MiLaS/releases).

| Platform | Archive | Application |
| --- | --- | --- |
| Linux x86_64 | `MiLaS-linux-x86_64.tar.gz` | `MiLaS.bin` |
| Windows x64 | `MiLaS-windows-x64.zip` | `MiLaS.exe` |

### Linux

1. Extract the archive:

   ```bash
   tar -xzf MiLaS-linux-x86_64.tar.gz
   ```

2. Open the extracted directory:

   ```bash
   cd MiLaS-linux-x86_64
   ```

3. Launch MiLaS:

   ```bash
   ./MiLaS.bin
   ```

### Windows

1. Extract `MiLaS-windows-x64.zip`.
2. Open the `MiLaS-windows-x64` folder.
3. Launch `MiLaS.exe`.

## Exploring Orbital Configurations

### Orbital parameters

MiLaS provides two independent sets of orbital parameters: **Reference** and
**Comparison**.

| Parameter | Meaning | Range | Approximate present-day value |
| --- | --- | --- | --- |
| Eccentricity | Shape of Earth's orbit | 0.0010–0.0679 | 0.0167 |
| Obliquity | Tilt of Earth's rotational axis | 22.10–24.50° | 23.44° |
| Precession | Position of the northern winter solstice relative to perihelion | 0–359° | 347° |

The **Today** button resets the respective configuration to present-day values.
The Comparison panel also provides presets for minimum and maximum eccentricity,
minimum and maximum obliquity, and the opposite precession phase.

The plots update when a slider is released.

### Orbital visualization

The visualization compares Earth's orbit and axial orientation for both
configurations, showing the positions of the solstices, equinoxes, perihelion,
and aphelion. Earth and its rotational axis are enlarged for visibility and are
not drawn to scale.

### Seasonal globes

The two globes show instantaneous top-of-atmosphere (TOA) insolation differences
(**Comparison − Reference**, in W/m²) at the Northern Hemisphere's summer and
winter solstices.

Blue indicates less incoming solar radiation in Comparison, red indicates more.
The shared colour scale is intentionally limited to ±250 W/m² to improve the
visual distinction of smaller changes.

The blue axis and **N** marker identify Earth's rotational axis and North Pole.

Press **Space** to pause or resume the automatic Earth rotation.

### Comparison table

The **Comparison vs Reference** table compares orbital parameters and Earth–Sun
distances at both solstices, including their differences.

### Annual Mean Insolation

The chart displays annual mean TOA insolation in W/m² as a function of latitude
for both configurations.

## Learning Examples

Explore the effects of the Milanković cycles through five guided [educational experiments](docs/LEARNING-EXAMPLES.md) designed for independent study and classroom demonstrations.

## Scope and Limitations

MiLaS calculates incoming solar radiation at the top of the atmosphere, not the
response of Earth's climate system. Atmospheric processes and climate feedbacks
are outside the scope of the model.

The model assumes a constant semi-major axis of 1 AU and a solar irradiance of
1361 W/m² at that distance. It compares idealized orbital configurations rather
than simulating their historical or future evolution over geological timescales.

MiLaS is intended for educational use and has not undergone independent external
scientific validation or peer review.

## Project Background

The idea for MiLaS originated during a university lecture on Earth's climate
history, where Stefan Caesar first encountered the Milanković cycles. He found
himself trying to visualize how Earth's orbit and axial orientation change and
how these changes affect the distribution of incoming solar radiation.

Later, while attending an introductory course on climate modelling, he proposed
developing an interactive model as his semester project to illustrate these
relationships.

MiLaS grew out of this original educational motivation: to make complex
astronomical relationships more intuitive, accessible, and easier to explore.

## Authorship and Acknowledgements

**Concept and product design:** Stefan Caesar conceived MiLaS as an interactive
educational model and defined its functional requirements, information
structure, scientific visualizations, and design direction.

**Technical implementation:** MiLaS was developed iteratively with ChatGPT
(OpenAI), based on Stefan Caesar's specifications, feedback, and decisions.
Generative AI also assisted with testing, technical review, and documentation.
The application itself performs its scientific calculations locally without AI.

**Earth texture:** Blue Marble: Next Generation, produced by Reto Stöckli,
NASA Earth Observatory, NASA Goddard Space Flight Center. Grayscale conversion
for MiLaS by Stefan Caesar. Credit: NASA Earth Observatory.
[Original image source](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/).
NASA is not affiliated with, and does not endorse or recommend, MiLaS.

## License

Original MiLaS project components that Stefan Caesar is entitled to license
are licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE).
MiLaS is freely available for permitted uses, including personal study,
university teaching, and noncommercial research. See [NOTICE](NOTICE) for the
required copyright notice.

Third-party software and assets, including the NASA-derived Earth texture,
remain subject to their own terms, as described in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

<!-- platform:linux:start -->
**Linux runtime notice:** The Linux standalone package uses and bundles
`libquadmath` under GNU LGPL 2.1-or-later. The license text and corresponding
GCC source are included in the archive under `LICENSES/GNU-LGPL-2.1.txt` and
`SOURCE/gcc-8.5.0-28.el8_10.alma.1.src.rpm`, respectively. See
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and the
[LGPL section 6 additional permission](LGPL-2.1-Section-6-Additional-Permission.md).
<!-- platform:linux:end -->

## Scientific Foundations

MiLaS uses established principles of Keplerian orbital mechanics, solar geometry,
and top-of-atmosphere insolation.

Selected scientific references:

- Berger, A. L. (1978). Long-Term Variations of Daily Insolation and Quaternary
  Climatic Changes. *Journal of the Atmospheric Sciences*, 35(12), 2362–2367.
- Kopp, G., & Lean, J. L. (2011). A New, Lower Value of Total Solar Irradiance:
  Evidence and Climate Significance. *Geophysical Research Letters*, 38, L01706.
  [DOI](https://doi.org/10.1029/2010GL045777)
- Hays, J. D., Imbrie, J., & Shackleton, N. J. (1976). Variations in the Earth's
  Orbit: Pacemaker of the Ice Ages. *Science*, 194(4270), 1121–1132.
  [DOI](https://doi.org/10.1126/science.194.4270.1121)
- [NASA JPL — Approximate Positions of the Planets](https://ssd.jpl.nasa.gov/planets/approx_pos.html).
