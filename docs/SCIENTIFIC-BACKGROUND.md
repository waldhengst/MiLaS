# Scientific Background

MiLaS explores how Earth's orbital configuration determines the amount and
spatial and seasonal distribution of incoming solar radiation. This document
explains the scientific assumptions, equations, and numerical methods behind
the application. For practical experiments, see the
[Learning Examples](LEARNING-EXAMPLES.md).

## Milanković cycles

Changes in Earth's orbit and axial orientation influence the geographical and
seasonal distribution of sunlight over geological timescales. These variations
are important drivers of long-term climate variability, including glacial and
interglacial cycles (Hays et al., 1976; NASA, 2020).

- **Eccentricity** describes the shape of the orbit. Its variations occur on
  several timescales, notably around 100,000 and 405,000 years.
- **Obliquity** describes the angle between Earth's rotational axis and the
  normal to its orbital plane. It varies predominantly over about 41,000 years.
- **Climatic precession** changes the position of the seasons relative to
  perihelion and aphelion. It reflects both axial precession and the changing
  orientation of the orbit, with characteristic periods near 19,000 and
  23,000 years.

MiLaS treats these parameters as independent inputs rather than calculating
their evolution through time. Long-term astronomical solutions, such as Laskar
et al. (2004), provide the context for these idealized experiments.

## Orbital parameters and conventions

| Quantity | Symbol | Range in MiLaS | Approximate present-day value |
| --- | --- | --- | --- |
| Eccentricity | $e$ | 0.0010–0.0679 | 0.0167 |
| Obliquity | $\varepsilon$ | 22.10–24.50° | 23.44° |
| Precession | $\gamma$ | 0–359° | 347° |

The adjustable ranges are educational choices, not absolute bounds on Earth's
orbital history. The present-day presets are rounded reference values rather
than an epoch-specific set of astronomical elements. The eccentricity and
obliquity are consistent with the NASA Earth Fact Sheet.

### Precession convention

In MiLaS, the precession angle $\gamma$ is the **true anomaly of Earth at the
Northern Hemisphere winter solstice**, measured from perihelion in the direction
of orbital motion. The true anomaly $\nu$ is the angle at the Sun between the
direction of perihelion and Earth's current position.

| Event | True anomaly (modulo 360°) |
| --- | --- |
| Perihelion | 0° |
| Northern spring equinox | $\gamma + 90^\circ$ |
| Northern summer solstice | $\gamma + 180^\circ$ |
| Northern autumn equinox | $\gamma + 270^\circ$ |
| Northern winter solstice | $\gamma$ |
| Aphelion | 180° |

A precession angle of 0° places northern winter at perihelion; 180° places
northern summer at perihelion. The present-day preset of 347° places northern
winter shortly before perihelion.

When a scientific reference specifies the **apparent solar longitude at
perihelion** $\varpi_\odot$, measured from the northern spring equinox, the
corresponding MiLaS angle is

$$
\gamma = (270^\circ - \varpi_\odot) \bmod 360^\circ.
$$

Other longitude conventions, including heliocentric orbital-element
conventions, require the appropriate conversion before using this relation.

## Orbital mechanics

The model assumes a Keplerian ellipse with semi-major axis $a=1\,\mathrm{AU}$
and the Sun at one focus. For elapsed time $t$ since perihelion and orbital
period $T$, the mean anomaly $M$ increases uniformly:

$$
M = \frac{2\pi t}{T}.
$$

The eccentric anomaly $E$ satisfies Kepler's equation:

$$
M = E - e\sin E.
$$

MiLaS solves this equation using Newton iteration. The true anomaly and
Earth–Sun distance follow from

$$
\nu = 2\mathrm{atan2}\left(\sqrt{1+e}\sin\frac{E}{2},\sqrt{1-e}\cos\frac{E}{2}\right),
$$

$$
r = \frac{a}{1\,\mathrm{AU}}(1-e\cos E)
  = \frac{1-e^2}{1+e\cos\nu}.
$$

Here $r$ is the numerical distance in AU (dimensionless), and the last equality
uses $a=1\,\mathrm{AU}$. The orbital-plane coordinates in AU are
$x=r\cos\nu$ and $y=r\sin\nu$. The perihelion and aphelion distances in AU
are $1-e$ and $1+e$, respectively.

Equal increments of mean anomaly correspond to equal increments of time, but
not to equal increments of true anomaly: Earth moves faster near perihelion and
slower near aphelion, as required by Kepler's second law. See NASA JPL for the
standard orbital relations.

## Solar geometry

Solar declination $\delta$ is the latitude at which the Sun is directly overhead.
With MiLaS's definition of precession,

$$
\delta = \arcsin[-\sin\varepsilon\cos(\nu-\gamma)].
$$

The declination equals $+\varepsilon$ at northern summer solstice,
$-\varepsilon$ at northern winter solstice, and zero at either equinox.

For latitude $\varphi$ and local solar hour angle $H$ (zero at local solar
noon), the cosine of the solar zenith angle $\theta_z$ is

$$
\cos\theta_z = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos H.
$$

The zenith angle determines the projected solar flux on a horizontal surface.
The following equations describe insolation at the top of the atmosphere (TOA).

## Instantaneous insolation

MiLaS adopts a constant solar irradiance at 1 AU of
$S_0=1361\,\mathrm{W\,m^{-2}}$, consistent with modern measurements and the
IAU nominal value (Kopp & Lean, 2011; Prša et al., 2016).

The inverse-square law gives the irradiance on a surface normal to the solar
rays as $S_0/r^2$. Accounting for the solar zenith angle, the instantaneous
insolation on a horizontal surface is

$$
Q_{\mathrm{inst}}(\varphi,H) = \frac{S_0}{r^2}\max(0,\cos\theta_z).
$$

The seasonal globes compare this quantity at the corresponding solstice of
both configurations, using the same latitude and local solar hour angle:

$$
\Delta Q_{\mathrm{inst}} = Q_{\mathrm{Comparison}}-Q_{\mathrm{Reference}}.
$$

The colour scale is intentionally fixed at ±250 W/m² to make smaller changes
more distinguishable. This limits the colour representation of extreme
values, not the numerical calculation. The animated rotation changes the
geographical locations being illuminated, rather than advancing the orbit
through the year.

## Daily mean insolation

To calculate the annual mean, MiLaS first integrates insolation over a full
rotation of Earth. Holding distance and declination constant during that
rotation, the sunset hour angle is

$$
H_0 = \arccos\left[\mathrm{clip}(-\tan\varphi\tan\delta,-1,1)\right].
$$

Clipping the argument accounts for polar night ($H_0=0$) and polar day
($H_0=\pi$). Integration of instantaneous insolation over the daylight interval,
divided by the full rotation period, yields

$$
Q_{\mathrm{day}} = \frac{S_0}{\pi r^2}\left(H_0\sin\varphi\sin\delta + \cos\varphi\cos\delta\sin H_0\right).
$$

This is the classical astronomical daily mean formulation described by Berger
(1978). The result is a mean flux density over the full day, including night,
expressed in W/m². Angles in these equations are evaluated in radians.

## Annual mean insolation

The annual mean at a given latitude is the time average of daily mean
insolation over a complete orbit:

$$
\overline{Q}(\varphi)=\frac{1}{T}\int_0^T Q_{\mathrm{day}}(\varphi,t)\,dt.
$$

MiLaS approximates this integral using 360 uniformly spaced mean anomalies
and evaluates the result at 73 latitudes from −90° to +90° in 2.5° increments.
Since the samples are uniformly spaced in time, an arithmetic mean is sufficient.

$$
\overline{Q}(\varphi)\approx\frac{1}{360}\sum_{i=0}^{359}Q_{\mathrm{day}}(\varphi,t_i).
$$

### Why precession changes seasonal but not annual mean insolation

For a Keplerian orbit, the time weighting in true anomaly is proportional to
$r^2$. Specifically, with the dimensionless distance defined above,

$$
\frac{dt}{T}=\frac{r^2}{2\pi\sqrt{1-e^2}}\,d\nu.
$$

The $r^2$ factor cancels the inverse-square dependence of irradiance during
annual integration. At fixed eccentricity and obliquity, shifting the seasonal
cycle relative to perihelion therefore leaves the analytical annual mean at each
latitude unchanged. Small differences in MiLaS can arise from finite sampling.

### Global annual mean

At any instant, a spherical Earth intercepts sunlight over its projected disc,
which has one quarter of its total surface area. Averaging over the orbit gives

$$
\overline{Q}_{\mathrm{global}} = \frac{S_0}{4\sqrt{1-e^2}}.
$$

Obliquity and precession redistribute insolation but do not change this global
annual mean. Eccentricity increases it slightly for fixed semi-major axis.

## Model assumptions and limitations

- Earth is spherical, the Sun is a point source, and the orbital motion is
  Keplerian. Planetary perturbations are not calculated.
- The semi-major axis, solar irradiance at 1 AU, and orbital parameters are
  constant throughout each simulated year.
- The model year is 365.256 days. Calendar positioning uses a simplified
  tropical year of 365.2422 days and anchors northern winter solstice to
  21 December. This is a visualization convention, not a precision ephemeris.
- Daily mean insolation holds the orbital state fixed during each rotation;
  annual mean insolation is evaluated at finite temporal and latitudinal resolution.
- The model calculates incoming TOA radiation, not absorbed radiation or the
  response of Earth's climate. Atmospheric absorption, surface albedo, oceans,
  ice sheets and climate feedbacks are not simulated.
- The modern geographical texture and enlarged Earth in the orbital view are
  illustrative. They do not reconstruct past geography or represent the true
  scale of the Earth–Sun system.

## Scientific validation

The mathematical formulation was examined against established orbital and
insolation relations. Selected numerical checks were repeated for this
document using separately calculated reference values. The model and model
regression tests used for these checks can be identified by their SHA-256
content hashes, independently of Git commit identifiers:

- `src/milas/model.py`: `fd224f812d09e3788f1820091744132dd84cbb4adf2d8737da8a78f0554a98a4`
- `tests/test_model.py`: `ab93d7f336f8ee9efda7a7fa1b2937905a0710d73cb72a359c811727e6e4bb29`

The checks below are not exhaustive tests of all possible configurations.

### Analytical reference cases

For a distance of 1 AU, with an obliquity of 23.44° at the solstices:

| Latitude | Season (Northern Hemisphere) | Daily mean TOA insolation (W/m²) |
| --- | --- | ---: |
| 0° | Equinox | 433.22 |
| 90° N | Summer solstice | 541.39 |
| 90° S | Summer solstice | 0.00 |
| 65° N | Summer solstice | 493.62 |
| 65° N | Winter solstice | 2.96 |

The equatorial equinox value follows directly from $S_0/\pi$ and the northern
polar summer value from $S_0\sin\varepsilon$. The 1 AU distance isolates solar
geometry and is not the actual distance at today's solstices.

### Numerical checks

| Check | Reference method | Maximum absolute difference |
| --- | --- | ---: |
| Kepler equation (1,800 states) | Bracketed root solver | 3.6 × 10⁻¹⁵ rad |
| Daily mean (105 cases) | Adaptive integration over solar hour angle | 2.3 × 10⁻¹³ W/m² |
| Annual mean (660 values) | Integration over 65,536 true-anomaly samples with Keplerian time weighting | 0.0048 W/m² |
| Global annual mean (60 configurations) | Analytical global mean; 256-node Gaussian latitude integration of model values | 0.0000054 W/m² |
| Annual mean invariance under precession | Five phases per eccentricity/obliquity pair | 0.0069 W/m² |

The annual checks covered four eccentricities (0.0010, 0.0167, 0.0400, 0.0679),
three obliquities (22.10°, 23.44°, 24.50°), five precession phases (0°, 90°,
180°, 270°, 347°), and eleven latitudes (−90°, −75°, −65°, −45°, −23.44°,
0°, 23.44°, 45°, 65°, 75°, 90°). The global check used a separate spatial
quadrature. The daily tests covered seven latitudes, five declinations and
three distances. The Kepler checks also included a circular orbit.

The observed differences are small relative to the insolation values and
consistent with floating-point rounding and numerical integration. These
results support use of the model for its intended educational purpose.

Development and validation were assisted by generative AI. The reference
calculations use distinct numerical methods, but this is not independent
external scientific validation, peer review or certification. These numerical
checks concern the source model, not the correctness of every graphical
interaction or the equivalence of distributed binaries to that snapshot.

## References

These sources provide scientific context and references for the mathematical
formulation and constants. They are not a claim that MiLaS implements the
complete astronomical models of the cited publications or that all sources
were consulted during its original development.

- Berger, A. L. (1978). Long-Term Variations of Daily Insolation and Quaternary
  Climatic Changes. *Journal of the Atmospheric Sciences*, 35(12), 2362–2367.
  [DOI](https://doi.org/10.1175/1520-0469%281978%29035%3C2362%3ALTVODI%3E2.0.CO%3B2).
- Kopp, G., & Lean, J. L. (2011). A New, Lower Value of Total Solar Irradiance:
  Evidence and Climate Significance. *Geophysical Research Letters*, 38, L01706.
  [DOI](https://doi.org/10.1029/2010GL045777).
- Prša, A., et al. (2016). Nominal Values for Selected Solar and Planetary
  Quantities: IAU 2015 Resolution B3. *The Astronomical Journal*, 152(2), 41.
  [DOI](https://doi.org/10.3847/0004-6256/152/2/41).
- NASA NSSDC. [Earth Fact Sheet](https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html).
- NASA JPL. [Approximate Positions of the Planets](https://ssd.jpl.nasa.gov/planets/approx_pos.html).

### Further reading

- Hays, J. D., Imbrie, J., & Shackleton, N. J. (1976). Variations in the Earth's
  Orbit: Pacemaker of the Ice Ages. *Science*, 194(4270), 1121–1132.
  [DOI](https://doi.org/10.1126/science.194.4270.1121).
- Laskar, J., et al. (2004). A Long-Term Numerical Solution for the Insolation
  Quantities of the Earth. *Astronomy & Astrophysics*, 428, 261–285.
  [DOI](https://doi.org/10.1051/0004-6361:20041335).
- NASA (2020). [Milankovitch (Orbital) Cycles and Their Role in Earth's Climate](https://science.nasa.gov/science-research/earth-science/milankovitch-orbital-cycles-and-their-role-in-earths-climate/).
- climlab. [Insolation documentation](https://climlab.readthedocs.io/en/stable/api/climlab.solar.insolation.html).
  A comparable formulation for further technical study; climlab is not a MiLaS dependency.

---

[Back to MiLaS](../README.md)
