// Generated with AI assistance (Claude Code) — reviewed by lane E (orchestrator)
// Hand-written Story copy. Numbers never live here: every number on the Story tab is read from the AOI's real
// summary.json / synthesis at render time. This file only holds the words around them (why a place matters,
// what radar physically sees, what it cannot see, what NISAR makes possible next).

/** Chapter order and per-place copy. `event` (reported date) picks the before/after passes (common.storyPair);
  * kind picks the headline metric: flood -> open water, fire -> forest HV drop (possible burn scar), else change. */
export const PLACES = {
  nepal_gandak: {
    kind: 'flood', label: 'Monsoon flood', color: '#5E81AC', continent: 'Asia', title: 'The river that leaves its banks',
    place: 'Gandak / Narayani river · Nepal–India border', event: '2026-09-27',
    why: 'The Gandak (called the Narayani in Nepal) leaves the Himalaya at the Valmikinagar barrage on the Nepal–India border and spreads across the Terai and the Bihar plain: some of the most flood-prone farmland in South Asia. Floods come with the monsoon, which is exactly when cloud hides the ground from optical satellites for weeks at a time.',
    radar: 'Calm flood water acts like a mirror and sends NISAR’s pulse away from the satellite, so new water turns dark in HH. Where water stands under crops and trees, the pulse bounces off the water and then the stems straight back, so HH gets brighter while HV stays flat: flooded vegetation, a flood that cameras miss even on clear days.',
    cantSee: [
      'The true peak: NISAR passes every 12 days here, so the highest water may have come and gone between two passes.',
      'Flood depth from radar alone. The 3D view estimates it from the shoreline and the bare-earth terrain (labelled as an estimate).',
      'Water under very dense canopy where neither HH nor HV changes.',
    ],
    next: 'Every monsoon flood on the Terai mapped through cloud within days of each pass, for relief, crop-loss insurance and planning when fields can be replanted.',
  },
  lake_poopo: {
    kind: 'drying', label: 'Drying lake', color: '#EBCB8B', continent: 'South America', title: 'A lake that turns to salt',
    place: 'Lake Poopó · Altiplano, Bolivia', event: null,
    why: 'Lake Poopó is Bolivia’s second-largest lake: a vast, very shallow saline lake on the Altiplano at about 3,700 m, fed mainly by the Desaguadero river from Lake Titicaca. It dried out almost completely in December 2015, and the Uru-Murato fishing communities that depended on it lost their livelihood. Drought, warming and river water taken for farming and mining all play a part.',
    radar: 'A surprise in the data: on windy passes, waves on this very shallow lake scatter NISAR’s pulse back, so the lake shows up bright; on calm passes it is dark. The dry salt crust left behind is dark as well. So the radar cannot count the water here, but you can watch the bright, windswept lake of November vanish by October. The lake’s area comes from Sentinel-2 (a different satellite), and every check point is tested against it.',
    cantSee: [
      'Water depth or volume: the lake is only centimetres to a few metres deep, far below what backscatter can measure.',
      'Wet versus dry salt crust everywhere: very smooth crust can look like water to radar.',
      'Why the lake shrank: drought, evaporation and water taken upstream all lower it the same way.',
    ],
    next: 'A 12-day water map of every shallow lake on the Altiplano, through the cloudy wet season, so water managers and fishing communities see a lake failing months before it is gone.',
  },
  nepal_rasuwa: {
    kind: 'mountain', label: 'Mountain hazard', color: '#B48EAD', continent: 'Asia', title: 'A valley where the mountain moves',
    place: 'Bhote Koshi / Trishuli valley · Rasuwa, Nepal', event: '2026-08-26',
    why: 'Rasuwa, north of Kathmandu, is where the Bhote Koshi cuts through the Himalaya from Tibet toward the Trishuli: a trade route over the Rasuwagadhi border crossing and a string of hydropower projects. Its slopes are so steep that rock-ice avalanches, landslides and debris flows can reach the river within minutes.',
    radar: 'Fresh debris and scoured ground change how rough the surface is, so the echo changes. But steep slopes facing away from the satellite get no radar at all (radar shadow) and look as dark as water. The app screens those out using the terrain: in this valley most of the “water” the radar first reported was really shadow.',
    cantSee: [
      'Anything inside radar shadow or layover on the steepest slopes, where the satellite has no clear line of sight.',
      'Whether a change is avalanche debris, a landslide or seasonal snow: they all change roughness the same way.',
      'Slow slope creep before a failure. That needs NISAR’s interferometric (phase) products, not the backscatter used here.',
    ],
    next: 'Landslide-dammed lakes and debris flows flagged after every pass whatever the monsoon cloud, and interferometry watching for the slow creep that comes before a slope fails.',
  },
  crosswhite_fire: {
    kind: 'fire', label: 'Wildfire', color: '#BF616A', continent: 'North America', title: 'A forest that lost its branches',
    place: 'Ochoco National Forest · central Oregon, USA', event: '2026-07-16',
    why: 'The Ochoco National Forest is a dry mix of pine forest and grassland where summer fire is part of the landscape. While a fire burns, smoke blinds optical satellites; afterwards, managers need to know where the forest canopy actually went.',
    radar: 'NISAR’s L-band waves are about 24 cm long, long enough to pass leaves and scatter around branches and trunks. That scattering is what makes forest bright in the cross-polarised (HV) channel. When fire strips branches, HV drops. Smoke is invisible to radar.',
    cantSee: [
      'Burn severity. A drop in HV says volume was lost, not how hot the fire burned.',
      'Fire versus logging, drought or wind-throw: all remove branches. Land cover narrows it down; it does not prove it.',
      'Open water. Most of this scene is dry grassland, which is radar-dark like water, so the water layer is not used here.',
    ],
    next: 'Forest biomass tracked through the years after the fire, showing where it grows back and where it does not. Measuring biomass is one of NISAR’s core goals.',
  },
  haylibubbi_volcano: {
    kind: 'volcano', label: 'Volcanic eruption', color: '#D08770', continent: 'Africa', title: 'A volcano wakes after 12,000 years',
    place: 'Hayli Gubbi · Afar Rift, Ethiopia', event: '2025-11-23',
    why: 'Hayli Gubbi is a shield volcano in Ethiopia’s Afar Rift, where the African continent is slowly pulling apart. It had no known eruption in the last ~12,000 years until 23 November 2025, when it sent an ash plume about 14 km high that drifted over the Red Sea toward Yemen, Oman, India and Pakistan and disrupted flights.',
    radar: 'NISAR passed on 22 November, the day before the eruption, and again on 4 December. Fresh ash and new lava change how rough the surface is, so the echo changes. The deeper signal, the ground swelling as magma pushed in, lives in the phase of the radar wave, which this app does not process.',
    reported: [{ text: 'Hayli Gubbi erupted on 23 November 2025, its first known eruption in the Holocene.', href: 'https://en.wikipedia.org/wiki/Hayli_Gubbi' }],
    cantSee: [
      'Ground deformation (uplift over the dike). That needs interferometry, NISAR’s other product line.',
      'Ash thickness. Backscatter shows that the surface changed, not by how much material.',
      'Most of the season: only 4 of 28 available passes were processed.',
    ],
    next: 'L-band interferometry stays coherent over desert and lava, so NISAR can measure centimetre-scale swelling from new magma every 12 days: an early-warning signal for remote volcanoes that nobody monitors on the ground.',
  },
  vatnajokull: {
    kind: 'melt', label: 'Melting ice', color: '#5BC0EB', continent: 'Europe', title: 'An ice cap melting, pass by pass',
    place: 'Southern Vatnajökull · Iceland', event: null,
    why: 'Vatnajökull is Iceland’s largest ice cap. Its southern outlet glaciers, Skeiðarárjökull and Breiðamerkurjökull, flow down to the coastal plain; Breiðamerkurjökull calves icebergs into the Jökulsárlón lagoon. Like most of Iceland’s glaciers it is losing mass, and every summer the melt climbs higher up the ice.',
    radar: 'Dry winter snow is almost transparent to L-band, so the ice cap looks bright. When snow starts to melt, liquid water in it absorbs the pulse and the snow turns dark. NISAR passes here in the evening, after a day of melting, so the wet snow is still wet. The app marks snow and ice that is at least 3 dB darker than its own dry winter self: the melt zone.',
    cantSee: [
      'How much ice was lost: wet snow shows where it is melting on each pass, not the thinning. That needs elevation change or interferometry.',
      'Melt between passes: a warm spell between two passes 12 days apart can come and go unseen.',
      'Rain on snow: winter rain also wets the snowpack and looks like melt.',
    ],
    next: 'A melt map of every glacier and ice sheet on Earth twice every 12 days, in sun or cloud, feeding sea-level and water-supply models with when and where melt really happens.',
  },
  khumbu_glacier: {
    kind: 'ice', label: 'Glacier', color: '#8FBCBB', continent: 'Asia', title: 'Ice below the highest mountain',
    place: 'Khumbu Glacier · Everest region, Nepal', event: null,
    why: 'The Khumbu Glacier flows from the Western Cwm below Everest, down the Khumbu Icefall and past Everest Base Camp; its lower tongue is buried under rock debris. Its meltwater feeds the Dudh Koshi, and like most Himalayan glaciers it is thinning.',
    radar: 'Dry snow is nearly transparent at L-band, while wet snow absorbs the pulse and turns dark. So the radar can tell when and where snow starts to melt, and debris and bare ice each have their own roughness. The scene runs from about 3,600 m up to Everest’s summit.',
    cantSee: [
      'How fast the ice moves. That needs feature tracking or interferometry between passes.',
      'Ice thickness and volume loss.',
      'A clean melt signal: the 4 passes come from three different processing versions (an early experimental one, then two newer ones), so part of any change is calibration, not ice. Vatnajökull, with 28 passes from one version, shows what melt looks like.',
    ],
    next: 'A melt-onset map every 12 days for every Himalayan glacier, plus ice-flow speed from tracking features between passes. Both feed water-supply forecasts for the people downstream.',
  },
};

/** How radar sees change: each card links a physical mechanism to the app layer that measures it. */
export const PRIMER = [
  { id: 'mirror', title: 'Calm water is a mirror', tag: 'HH dark', layer: 'water',
    text: 'The pulse glances off a smooth surface and never comes back. New water shows up as new darkness.' },
  { id: 'volume', title: 'Forest is a volume', tag: 'HV bright', layer: 'hv',
    text: 'Waves scatter around branches and come back with their polarisation turned. Healthy forest is bright in HV.' },
  { id: 'corner', title: 'Flooded forest is a corner', tag: 'HH brighter', layer: 'fv',
    text: 'Water plus upright trunks make a corner reflector that bounces the pulse straight back. Flooding under canopy gets brighter, not darker.' },
  { id: 'burn', title: 'Burned forest loses its volume', tag: 'HV drops', layer: 'burn',
    text: 'Fewer branches, less scattering. A drop in HV marks where the canopy went: fire, logging or storm.' },
  { id: 'shadow', title: 'Steep slopes hide in shadow', tag: 'dark, not water', layer: 'water',
    text: 'Slopes facing away from the satellite get no radar at all. The app uses terrain to keep that shadow out of the water count.' },
  { id: 'bands', title: 'Longer waves see deeper', tag: 'L-band 24 cm', layer: null,
    text: 'NISAR’s L-band (24 cm) passes leaves and reaches branches and ground. C-band satellites such as Sentinel-1 (a different satellite, 5.6 cm) mostly stop at the leaves.' },
];

export const DRIVER_GROUPS = [
  { key: 'water', label: 'Water', drivers: ['flooding', 'water receding', 'flooded vegetation'] },
  { key: 'people', label: 'People: farming', drivers: ['crop growth', 'harvest'] },
  { key: 'forest', label: 'Forest loss', drivers: ['biomass loss'] },
  { key: 'ground', label: 'Ground disturbed', drivers: ['surface disturbance'] },
];

export const NEXT_INTRO = 'NISAR is the first satellite to carry both L-band and S-band radar, imaging almost all of Earth’s land and ice twice every 12 days. This app uses one of its products (backscatter). What the full mission makes possible:';

export const LIMITS_ALL = [
  { t: 'Between passes is blank', d: 'A change happened somewhere in a 12-day window. The exact day is not measured.' },
  { t: 'Dark is not always water', d: 'Smooth water, radar shadow, wet snow, dry grass and bare soil all look dark. Terrain and land cover screen out some of this, not all of it.' },
  { t: 'Causes are hypotheses', d: 'Driver labels come from physical rules (which channel changed, on what land cover), not from ground truth. Many regions stay “uncertain” on purpose.' },
  { t: 'Areas are estimates', d: 'Thresholds are refit for each pass, and speckle makes small regions noisy. Regions under 0.5 km² are hidden by default.' },
  { t: 'No phase, no motion', d: 'Ground swelling, glacier speed and slope creep need interferometry. This app reads backscatter only.' },
  { t: 'A sample of the season', d: 'Hayli Gubbi and Khumbu use 4 passes each; Vatnajökull and Lake Poopó use 25–28, the other places 6–10.' },
];

export const SOURCES = [
  { name: 'NISAR L2 GCOV (HH, HV backscatter)', who: 'NASA–ISRO, via NASA ASF DAAC', role: 'The measurement: every brightness, water and change number', href: 'https://asf.alaska.edu/' },
  { name: 'ESA WorldCover 2021, 10 m', who: 'European Space Agency', role: 'Land cover for the driver rules, flooded vegetation and permanent water', href: 'https://esa-worldcover.org/' },
  { name: 'FABDEM bare-earth elevation', who: 'University of Bristol / Fathom', role: '3D terrain with trees and buildings removed', href: 'https://data.bris.ac.uk/data/dataset/s5hqmjcdj8yo2ibzi9b4ew3sn' },
  { name: 'Copernicus DEM GLO-30', who: 'ESA / Airbus', role: 'Slope screen for radar shadow (the surface NISAR geocodes against)', href: 'https://registry.opendata.aws/copernicus-dem/' },
  { name: 'Meta / WRI global canopy height, 1 m', who: 'Meta & World Resources Institute', role: 'Tree heights in the 3D view', href: 'https://registry.opendata.aws/dataforgood-fb-forests/' },
  { name: 'UMD GLAD forest height 2019', who: 'University of Maryland (GEDI-calibrated)', role: 'Independent check: tree heights are drawn only when the two agree within 5 m', href: 'https://glad.umd.edu/dataset/gedi' },
  { name: 'NASA OPERA RTC-S1 (Sentinel-1 C-band VH)', who: 'NASA JPL OPERA, via ASF DAAC (a different satellite)', role: 'Different frequency, same ground: checks the wildfire’s L-band forest loss at C-band', href: 'https://www.jpl.nasa.gov/go/opera/' },
  { name: 'Sentinel-2 L2A imagery', who: 'ESA Copernicus via Element 84 Earth Search on AWS (a different satellite)', role: 'Independent optical check at every check point (water, burn severity, vegetation, snow, surface) and across the whole fire; never used as the measurement', href: 'https://registry.opendata.aws/sentinel-2-l2a-cogs/' },
  { name: 'OpenStreetMap place names', who: '© OpenStreetMap contributors, via Nominatim', role: 'Names of the nearest village or feature for each check point', href: 'https://www.openstreetmap.org/copyright' },
];

/** Optional: the team's own words (R15, personal connection). Rendered only when filled in. */
export const TEAM = { title: '', text: '' };
