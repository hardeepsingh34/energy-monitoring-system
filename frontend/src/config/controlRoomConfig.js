export const plant = {
  name: "Venture Kontrol Solution",

  incomingRating: null,
  transformerRating: null,
  panelRating: null,

  mainMeterId: "192.168.0.122:502:1",

  feeders: [
    {
      name: "Meter 1",
      id: "127.0.0.1:1575:1",
      type: "meter",
    },
    {
      name: "Meter 2",
      id: "127.0.0.1:1574:1",
      type: "meter",
    },
    {
      name: "Furnace",
      id: "127.0.0.1:1547:1",
      type: "furnace",
    },
    {
      name: "Utilities",
      id: "127.0.0.1:1548:1",
      type: "motor",
    },
    {
      name: "Lighting",
      id: "127.0.0.1:1549:1",
      type: "light",
    },
    {
      name: "Workshop",
      id: "127.0.0.1:1550:1",
      type: "motor",
    },
  ],
};