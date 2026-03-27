[out:json][timeout:25];

// Define Bangalore area
area(id:3607902476)->.searchArea;

// Get railway tracks
(
  way["railway"="rail"](area.searchArea);
  node["railway"="station"](area.searchArea);
  node["railway"="junction"](area.searchArea);
);

// Output
out body;
>;
out skel qt;