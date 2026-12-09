// 03_export_reference.js
// Independent reference data for the cross-check (NOT model inputs):
//   ERA5-Land monthly: soil moisture in 4 layers, skin temperature, 2 m air temperature, precipitation
//   SMAP L4 (SPL4SMGP v008, replaces v007): surface (0-5 cm) and root-zone (0-100 cm) soil moisture
// Sampled at the same 1,721 points, monthly, one export task per year (2016-2025).
// Run each task from the Tasks tab. Missing values are written as -9999.
// Version 2: sampled at scale 20 (version 1 used scale 10000 and picked different pixels for about 14% of rows).
//
// Notes
//  * SMAP L4 is model-based. During instrument outages (19 Jun-23 Jul 2019 and
//    6 Aug-20 Sep 2022) it is land-model simulation without SMAP observations.
//  * ERA5-Land temperatures are in Kelvin, precipitation in metres per month.
//  * Both products are about 9-11 km, so many points share one pixel.

var ASSET_ID = 'projects/crop-stress-kannur/assets/kannur_points';
var YEARS = [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025];
var NODATA = -9999;

var points = ee.FeatureCollection(ASSET_ID);
print('Points loaded (expect 1721):', points.size());

var ERA_BANDS = ['volumetric_soil_water_layer_1', 'volumetric_soil_water_layer_2',
                 'volumetric_soil_water_layer_3', 'volumetric_soil_water_layer_4',
                 'skin_temperature', 'temperature_2m', 'total_precipitation_sum'];
var ERA_NAMES = ['era5_sm1', 'era5_sm2', 'era5_sm3', 'era5_sm4',
                 'era5_skin_k', 'era5_t2m_k', 'era5_precip_m'];
var SMAP_BANDS = ['sm_surface', 'sm_rootzone'];
var SMAP_NAMES = ['smap_surface', 'smap_rootzone'];

function toFloatBands(img) {
  return img.toFloat();
}

function monthImage(year, m) {
  var start = ee.Date.fromYMD(year, m, 1);
  var end = start.advance(1, 'month');

  var era = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR')
    .filterDate(start, end).select(ERA_BANDS, ERA_NAMES)
    .map(toFloatBands).mean();

  var smapCol = ee.ImageCollection('NASA/SMAP/SPL4SMGP/008')
    .filterDate(start, end).select(SMAP_BANDS, SMAP_NAMES).map(toFloatBands);
  var smap = smapCol.mean();
  var nImages = ee.Image.constant(smapCol.size()).toFloat().rename('smap_n');

  return era.addBands(smap).addBands(nImages).unmask(NODATA);
}

var COLUMNS = ['point_id', 'lon', 'lat', 'year', 'month']
  .concat(ERA_NAMES).concat(SMAP_NAMES).concat(['smap_n']);

YEARS.forEach(function (year) {
  var months = ee.List.sequence(1, 12).map(function (m) {
    m = ee.Number(m).int();
    return monthImage(year, m).sampleRegions({
      collection: points,
      properties: ['point_id', 'lon', 'lat'],
      scale: 20,   // same sampling scale as 02_export_monthly.js, so each point gets the same ERA5-Land pixel
      tileScale: 4
    }).map(function (f) {
      return f.set({year: year, month: m});
    });
  });

  Export.table.toDrive({
    collection: ee.FeatureCollection(months).flatten(),
    description: 'kannur_reference_' + year,
    folder: 'crop_stress_gee_ref20',   // new Drive folder so the first (10 km sampling) export is not mixed up
    fileFormat: 'CSV',
    selectors: COLUMNS
  });
});

print('Created tasks for years:', YEARS, '- open the Tasks tab and click Run on each.');