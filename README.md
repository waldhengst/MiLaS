# MiLaS — Milanković Lab for Solar Insolation

<p align="center">
  <img src="assets/branding/logo.png" alt="MiLaS — Explore Earth's orbit, seasons, and solar insolation." width="760">
</p>

MiLaS is an interactive scientific desktop application for exploring how Earth's
orbital configuration affects the seasonal and geographical distribution of
incoming solar radiation. Designed for students, educators, and science
enthusiasts, it helps make the Milanković cycles and their astronomical
influence on Earth's climate more intuitive.

**[Download MiLaS](https://github.com/waldhengst/MiLaS/releases)**

<p align="center">
  <img src="assets/screenshots/combined-effects.png" alt="MiLaS application showing the combined effects of orbital parameters.">
</p>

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

The Windows v1.0.0 archive requires the latest supported Microsoft Visual C++
Redistributable (x64). If it is missing or outdated, install it directly from
[Microsoft](https://aka.ms/vc14/vc_redist.x64.exe). Other releases may have
different runtime requirements; consult the runtime notes included with the
actual archive.

1. Extract `MiLaS-windows-x64.zip`.
2. Open the `MiLaS-windows-x64` folder.
3. Launch `MiLaS.exe`.

No Python installation is required.

## Exploring Orbital Configurations

### Orbital parameters

MiLaS provides two independent sets of orbital parameters: **Reference** and
**Comparison**.

| Parameter | Meaning | Range | Approximate present-day value |
| --- | --- | --- | --- |
| Eccentricity (e) | Shape of Earth's orbit | 0.0010–0.0679 | 0.0167 |
| Obliquity (ε) | Tilt of Earth's rotational axis | 22.10–24.50° | 23.44° |
| Precession (γ) | Position of the northern winter solstice relative to perihelion | 0–359° | 347° |

The **Today** button resets the respective configuration to present-day values.
The **Quick Presets (Comparison)** panel provides minimum and maximum eccentricity
(e min / e max), minimum and maximum obliquity (ε min / ε max), and the opposite
precession phase (γ + 180°).

The plots update when a slider is released.

### Orbital visualization

The visualization compares Earth's orbit and axial orientation for both
configurations, showing the positions of the solstices, equinoxes, perihelion,
and aphelion. Earth and its rotational axis are enlarged for visibility and are
not drawn to scale.

<p align="center">
  <img src="assets/screenshots/orbital-visualization.png" alt="Comparison of Earth's orbital configurations and astronomical seasons.">
</p>

### Seasonal globes

The two globes show instantaneous top-of-atmosphere (TOA) insolation differences
(**Comparison − Reference**, labelled **ΔTOA** in W/m²) at the June and
December solstices.

Blue indicates less incoming solar radiation in Comparison, red indicates more.
The shared colour scale is intentionally limited to ±250 W/m² to improve the
visual distinction of smaller changes.

The blue axis and **N** marker identify Earth's rotational axis and North Pole.

Press **Space** to pause or resume the automatic Earth rotation.

<p align="center">
  <img src="assets/screenshots/seasonal-globes.png" alt="Instantaneous insolation differences at the June and December solstices.">
</p>

### Comparison table

The **Orbital Comparison** table compares orbital parameters and Earth–Sun
distances at both solstices, including their differences.

<p align="center">
  <img src="assets/screenshots/comparison-table.png" alt="Comparison of orbital parameters and Earth–Sun distances.">
</p>

### Annual Mean Insolation

The chart displays annual mean TOA insolation in W/m² as a function of latitude
for both configurations.

<p align="center">
  <img src="assets/screenshots/annual-mean-insolation.png" alt="Annual mean insolation by latitude for the reference and comparison configurations.">
</p>

## Learning Examples

Explore the effects of the Milanković cycles through five guided [educational experiments](docs/LEARNING-EXAMPLES.md) designed for independent study and classroom demonstrations.

## Scientific Foundations
MiLaS uses established principles of Keplerian orbital mechanics, solar geometry, and top-of-atmosphere insolation.

The [Scientific Background](docs/SCIENTIFIC-BACKGROUND.md) provides a detailed description of the mathematical foundations, model assumptions, numerical methods, scientific validation, and references.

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
history, where waldhengst first encountered the Milanković cycles. He found
himself trying to visualize how Earth's orbit and axial orientation change and
how these changes affect the distribution of incoming solar radiation.

Later, while attending an introductory course on climate modelling, he proposed
developing an interactive model as his semester project to illustrate these
relationships.

MiLaS grew out of this original educational motivation: to make complex
astronomical relationships more intuitive, accessible, and easier to explore.

## Authorship and Acknowledgements

**Concept and product design:** waldhengst conceived MiLaS as an interactive
educational model and defined its functional requirements, information
structure, scientific visualizations, and design direction.

**Technical implementation:** MiLaS was developed iteratively with ChatGPT
(OpenAI), based on waldhengst's specifications, feedback, and decisions.
Generative AI also assisted with testing, technical review, and documentation.
The application itself performs its scientific calculations locally without AI.

**Earth texture:** Blue Marble: Next Generation, produced by Reto Stöckli,
NASA Earth Observatory, NASA Goddard Space Flight Center. Grayscale conversion
for MiLaS by waldhengst. Credit: NASA Earth Observatory.
[Original image source](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/).
NASA is not affiliated with, and does not endorse or recommend, MiLaS.

## Feedback

Bug reports and scientific or documentation corrections are welcome via [GitHub Issues](https://github.com/waldhengst/MiLaS/issues).

MiLaS is an independent educational project provided without guaranteed support or ongoing maintenance.

## License

Original MiLaS project components that waldhengst is entitled to license
are licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE).
MiLaS is freely available for permitted uses, including personal study,
university teaching, and noncommercial research. See [NOTICE](NOTICE) for the
required copyright notice.

Third-party software and assets, including the NASA-derived Earth texture,
remain subject to their own terms, as described in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

<!-- platform:linux:start -->
**Linux runtime notice:** MiLaS v1.0.0 uses and bundles `libquadmath` under
GNU LGPL 2.1-or-later in its Linux standalone distribution. The license text
and corresponding GCC source are in `LICENSES/GNU-LGPL-2.1.txt` and
`SOURCE/gcc-8.5.0-28.el8_10.alma.1.src.rpm` in that archive. For other releases,
see the applicable runtime notices and source materials included with the
actual package. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and the
[LGPL section 6 additional permission](LGPL-2.1-Section-6-Additional-Permission.md).
<!-- platform:linux:end -->
