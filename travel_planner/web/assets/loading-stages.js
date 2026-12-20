// Lucide line icon geometry (ISC License; see ./vendor/licenses/Lucide-LICENSE.txt).
// Selected icons are normalized to stroke-only path data for sequential drawing.

export const LUCIDE_ICONS = Object.freeze({
  "map-pin": Object.freeze([
    "M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0",
    "M9 10a3 3 0 1 0 6 0a3 3 0 1 0-6 0",
  ]),
  route: Object.freeze([
    "M9 5h8.5a1 1 0 0 1 0 7h-11a1 1 0 0 0 0 7H15",
    "M15 19a3 3 0 1 0 6 0a3 3 0 1 0-6 0",
    "M3 5a3 3 0 1 0 6 0a3 3 0 1 0-6 0",
  ]),
  "list-checks": Object.freeze([
    "M13 5h8",
    "M13 12h8",
    "M13 19h8",
    "m3 17 2 2 4-4",
    "m3 7 2 2 4-4",
  ]),
  compass: Object.freeze([
    "M2 12a10 10 0 1 0 20 0a10 10 0 1 0-20 0",
    "m16.24 7.76-1.804 5.411a2 2 0 0 1-1.265 1.265L7.76 16.24l1.804-5.411a2 2 0 0 1 1.265-1.265z",
  ]),
  wallet: Object.freeze([
    "M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1",
    "M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4",
  ]),
  "car-front": Object.freeze([
    "m21 8-2 2-1.5-3.7A2 2 0 0 0 15.646 5H8.4a2 2 0 0 0-1.903 1.257L5 10 3 8",
    "M7 14h.01",
    "M17 14h.01",
    "M5 10H19A2 2 0 0 1 21 12V16A2 2 0 0 1 19 18H5A2 2 0 0 1 3 16V12A2 2 0 0 1 5 10Z",
    "M5 18v2",
    "M19 18v2",
  ]),
  luggage: Object.freeze([
    "M6 20a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2",
    "M8 18V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v14",
    "M10 20h4",
    "M14 20a2 2 0 1 0 4 0a2 2 0 1 0-4 0",
    "M6 20a2 2 0 1 0 4 0a2 2 0 1 0-4 0",
  ]),
  "clipboard-check": Object.freeze([
    "M9 2H15A1 1 0 0 1 16 3V5A1 1 0 0 1 15 6H9A1 1 0 0 1 8 5V3A1 1 0 0 1 9 2Z",
    "M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2",
    "m9 14 2 2 4-4",
  ]),
});

export const STAGES = Object.freeze([
  Object.freeze({
    id: "destination",
    icon: "map-pin",
    phrase: "Gathering destination details",
  }),
  Object.freeze({
    id: "routes",
    icon: "route",
    phrase: "Finding the best routes",
  }),
  Object.freeze({
    id: "itinerary",
    icon: "list-checks",
    phrase: "Curating your itinerary",
  }),
  Object.freeze({
    id: "scouting",
    icon: "compass",
    phrase: "Scouting hidden gems",
  }),
  Object.freeze({
    id: "budget",
    icon: "wallet",
    phrase: "Balancing the budget",
  }),
  Object.freeze({
    id: "drive",
    icon: "car-front",
    phrase: "Mapping the scenic drive",
  }),
  Object.freeze({
    id: "packing",
    icon: "luggage",
    phrase: "Packing the plan",
  }),
  Object.freeze({
    id: "checks",
    icon: "clipboard-check",
    phrase: "Checking the details",
  }),
]);
