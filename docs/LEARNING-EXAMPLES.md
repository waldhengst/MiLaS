# Exploring the Milanković Cycles with MiLaS

These five experiments illustrate how eccentricity, obliquity, and precession
influence the seasonal and geographical distribution of solar insolation.
They can be used for independent study or classroom demonstrations.

For each experiment, set the **Reference** and **Comparison** parameters as
shown. Predict the outcome before examining the visualization, then compare
both seasonal globes, the comparison table, and the annual mean chart as
appropriate. Expected findings are provided below each experiment.

All experiments use idealized orbital configurations, not reconstructions of
particular periods in Earth's history.

## 1. Eccentricity — The effect of Earth–Sun distance

**Question:** How does the shape of Earth's orbit influence seasonal insolation?

| Parameter | Reference | Comparison |
| --- | ---: | ---: |
| Eccentricity | 0.0010 | 0.0679 |
| Obliquity | 23.44° | 23.44° |
| Precession | 347° | 347° |

### Explore

1. Compare the shapes of the two orbits and the Earth–Sun distances at both
   solstices.
2. Examine the illuminated regions of both seasonal globes. Which solstice
   shows an increase in insolation, and which shows a decrease?
3. Compare the annual mean curves. Is the difference as pronounced as the
   seasonal differences?

<details>
<summary>Expected findings</summary>

Increasing eccentricity increases the difference between perihelion and
aphelion distances. In this configuration, northern winter occurs close to
perihelion and northern summer close to aphelion. The more eccentric orbit
therefore receives more insolation at the northern winter solstice and less
at the northern summer solstice, wherever the Sun is above the horizon.

Solar irradiance varies inversely with the square of the Earth–Sun distance.
The annual mean insolation increases slightly with eccentricity, but the
seasonal differences are much more pronounced.

<p align="center">
  <img src="../assets/screenshots/eccentricity.png" alt="Experiment 1: changing eccentricity.">
</p>

</details>

## 2. Obliquity — Redistribution of solar insolation

**Question:** How does a greater axial tilt affect insolation at different
latitudes?

| Parameter | Reference | Comparison |
| --- | ---: | ---: |
| Eccentricity | 0.0167 | 0.0167 |
| Obliquity | 22.10° | 24.50° |
| Precession | 347° | 347° |

### Explore

1. Compare the orientation of Earth's rotational axis in the orbital
   visualization.
2. Examine how the insolation differences vary with latitude on both seasonal
   globes. Pay particular attention to the summer hemisphere and the boundaries
   of the illuminated regions.
3. Compare annual mean insolation near the equator and the poles. Where does
   it increase, and where does it decrease?

<details>
<summary>Expected findings</summary>

A greater obliquity increases the seasonal contrast in solar illumination,
particularly at high latitudes. The summer hemisphere tilts further towards
the Sun and the winter hemisphere further away. The subsolar latitude and
the boundaries of polar day and polar night shift accordingly.

In the annual mean chart, higher latitudes receive more insolation and the
equatorial region receives less. Obliquity redistributes insolation without
changing the global annual mean when eccentricity remains constant.

<p align="center">
  <img src="../assets/screenshots/obliquity.png" alt="Experiment 2: changing obliquity.">
</p>

</details>

## 3. Precession — Changing the timing of the seasons

**Question:** Why can precession strongly affect seasonal insolation while
leaving annual mean insolation essentially unchanged?

| Parameter | Reference | Comparison |
| --- | ---: | ---: |
| Eccentricity | 0.0679 | 0.0679 |
| Obliquity | 23.44° | 23.44° |
| Precession | 347° | 167° |

### Explore

1. Locate the solstices and perihelion on both orbits. How does the 180° change
   in precession shift the seasons relative to perihelion and aphelion?
2. Compare the Earth–Sun distances and the insolation patterns at both
   solstices.
3. Examine the annual mean chart. Do the curves separate appreciably?
4. Repeat the experiment with eccentricity set to 0.0010 in both configurations.
   How does this affect the seasonal differences?

<details>
<summary>Expected findings</summary>

The opposite precession phase reverses the Earth–Sun distances at the two
solstices. Northern summer moves close to perihelion, increasing its insolation,
while northern winter moves close to aphelion, reducing its insolation.

The annual mean curves overlap to within numerical resolution. In the idealized
Keplerian model, the higher irradiance near perihelion is balanced by the shorter
time spent there. At fixed obliquity and eccentricity, the analytical annual
mean at each latitude is independent of precession.

With an almost circular orbit, the difference between perihelion and aphelion
becomes small, so the seasonal insolation effect of precession becomes much
weaker.

<p align="center">
  <img src="../assets/screenshots/precession.png" alt="Experiment 3: opposite precession phases.">
</p>

</details>

## 4. Combined effects — Reinforcement and compensation

**Question:** Can different orbital parameters reinforce or counteract one
another?

| Parameter | Reference | Comparison A | Comparison B |
| --- | ---: | ---: | ---: |
| Eccentricity | 0.0010 | 0.0679 | 0.0679 |
| Obliquity | 22.10° | 24.50° | 24.50° |
| Precession | 180° | 180° | 0° |

Keep the Reference configuration unchanged throughout the experiment. Enter
Comparison A first, then Comparison B.

### Explore

1. With Comparison A, examine the northern summer solstice globe. How do
   increased obliquity and a smaller summer Earth–Sun distance affect the
   northern polar region?
2. Switch to Comparison B. What changes when northern summer occurs at
   aphelion instead?
3. Compare the annual mean curves for both comparisons against Reference.
   Does the change in precession substantially alter their annual mean pattern?

<details>
<summary>Expected findings</summary>

In Comparison A, greater obliquity and the proximity of the Sun at northern
summer both increase insolation in the northern polar region.

In Comparison B, the greater obliquity still favours summer insolation at high
latitudes, but the larger Earth–Sun distance reduces it. These effects oppose
one another and can even reverse the sign of the insolation difference, as
occurs at the North Pole in this example.

The two comparison configurations have essentially the same annual mean curve
because only their precession differs. Both redistribute annual mean insolation
towards higher latitudes relative to the reference, with an additional small
increase in the global annual mean due to their greater eccentricity.

<p align="center">
  <img src="../assets/screenshots/combined-effects.png" alt="Experiment 4: Comparison A, increased eccentricity and obliquity with northern summer at perihelion.">
</p>

</details>

## 5. Hemispheric asymmetry — Summers in opposite hemispheres

**Question:** Why can the orbital configuration favour summer insolation in
one hemisphere over the other?

| Parameter | Reference | Comparison A | Comparison B |
| --- | ---: | ---: | ---: |
| Eccentricity | 0.0679 | 0.0679 | 0.0679 |
| Obliquity | 23.44° | 23.44° | 23.44° |
| Precession | 90° | 0° | 180° |

Keep Reference unchanged and examine Comparison A and Comparison B in turn.
Remember that the northern winter solstice is also the southern summer solstice.

### Explore

1. In Reference, compare the Earth–Sun distances at the two solstices.
2. In Comparison A, examine the illuminated northern high latitudes at the
   northern summer solstice and the illuminated southern high latitudes at the
   northern winter solstice. Which hemisphere receives enhanced summer insolation
   relative to Reference?
3. Switch to Comparison B. Does the hemispheric pattern reverse?
4. Consider why a stronger summer insolation in one hemisphere does not by
   itself establish how its climate will respond.

<details>
<summary>Expected findings</summary>

In Reference, the Earth–Sun distances at the solstices are equal. In Comparison
A, southern summer occurs at perihelion and northern summer at aphelion.
Southern summer insolation is therefore enhanced, while northern summer
insolation is reduced relative to Reference.

In Comparison B, the pattern reverses. Precession changes which hemisphere
experiences summer closer to the Sun, while the axial tilt determines the
seasonal solar geometry.

Actual climate responses also depend on atmospheric and ocean circulation,
surface properties, ice sheets, and feedbacks. MiLaS isolates the astronomical
influence rather than predicting these responses.

</details>

---

[Back to MiLaS](../README.md)
