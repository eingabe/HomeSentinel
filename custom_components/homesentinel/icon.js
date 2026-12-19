// The beacon and radio arcs are cut out of the house-shaped shield.
window.customIcons ??= {};
window.customIcons.homesentinel = {
  getIcon: async () => ({
    viewBox: "0 0 24 24",
    path: "M12 0.6Q12.45 .6 13 1L16 3.3V2.8Q16 2 17 2H18.5Q19.5 2 19.5 3V6L22 8V11.5Q22 19 12 23.6Q2 19 2 11.5V8L11 1Q11.55 .6 12 .6Z M5 10.1L6.5 11.5Q12 5.9 17.5 11.5L19 10.1Q12 3 5 10.1Z M8 13L9.4 14.4Q12 11.6 14.6 14.4L16 13Q12 8.6 8 13Z M10.3 16.8A1.7 1.7 0 1 0 13.7 16.8A1.7 1.7 0 1 0 10.3 16.8Z"
  }),
  getIconList: async () => [{name:"beacon"}]
};
