# Vendored Loading Artwork Attribution

The web UI preparation view uses the following open-source assets, vendored locally so
the page remains offline-safe and same-origin.

## Lucide icons

- Source: Lucide (https://lucide.dev), open-source icon toolkit.
- License: ISC License; icons derived from the Feather project are MIT licensed.
- Copyright: Lucide Icons and Contributors (ISC); Cole Bemis (MIT for Feather-derived icons).
- Local use: `travel_planner/web/assets/loading-stages.js` contains selected icon path
  geometry for the loading stages (`map-pin`, `route`, `list-checks`, `compass`, `wallet`,
  `car-front`, `luggage`, `clipboard-check`).
- Full notices: `Lucide-LICENSE.txt` in this directory.

## Vivus

- Source: Vivus (https://github.com/maxwellito/vivus), SVG line-drawing library.
- Version: 0.4.6.
- License: MIT License.
- Copyright: maxwellito.
- Local use: `travel_planner/web/assets/vendor/vivus.module.js` is a local ES module
  wrapper around the vendored Vivus build; it draws the stage icons stroke by stroke.
- Full notice: `Vivus-LICENSE.txt` in this directory.
