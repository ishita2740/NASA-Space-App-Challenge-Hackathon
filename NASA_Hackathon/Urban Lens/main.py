import geopandas as gpd
import folium
import rasterio
from rasterio.mask import mask
import numpy as np
import glob
import os
from branca.colormap import linear

# ----------------------------
# 1️⃣ Load Chandigarh sectors GeoJSON
# ----------------------------
sectors = gpd.read_file("chandigarh.geojson")
sectors = sectors[sectors.geometry.type.isin(['Polygon','MultiPolygon'])]

# ----------------------------
# 2️⃣ Dataset folders
# ----------------------------
dataset_current = r"C:\Users\ishit\Downloads\DatasetNASA"      # Current year TIFFs
dataset_trend   = r"C:\Users\ishit\Downloads\GreenTrendDataset" # 2023 & 2024 TIFFs

# ----------------------------
# 3️⃣ Function: mean index per sector from multiple TIFFs
# ----------------------------
def mean_savi_per_sector(tiff_files):
    sector_savi_all = {name: [] for name in sectors['name']}
    
    for tiff_file in tiff_files:
        with rasterio.open(tiff_file) as dataset:
            sectors_proj = sectors.to_crs(dataset.crs)
            
            for idx, row in sectors_proj.iterrows():
                geom = [row['geometry']]
                try:
                    out_image, _ = mask(dataset, geom, crop=True)
                    savi_values = out_image[0].astype('float32')
                    
                    # Mask nodata values
                    mask_valid = savi_values != dataset.nodata
                    if np.any(mask_valid):
                        # Rescale if required (HLSS30 may already be scaled)
                        mean_savi = np.nanmean(savi_values[mask_valid])
                    else:
                        mean_savi = np.nan
                except ValueError:
                    mean_savi = np.nan
                sector_savi_all[row['name']].append(mean_savi)
    
    # Average across TIFFs
    mean_savi_list = []
    for sector in sectors['name']:
        values = [v for v in sector_savi_all[sector] if not np.isnan(v)]
        mean_savi_list.append(np.mean(values) if values else np.nan)
    return mean_savi_list

# ----------------------------
# 4️⃣ Current SAVI
# ----------------------------
tiff_current_files = glob.glob(os.path.join(dataset_current, "*.tif"))
sectors['current_savi'] = mean_savi_per_sector(tiff_current_files)

# ----------------------------
# 5️⃣ Trend SAVI (2023 & 2024)
# ----------------------------
tiff_trend_files = glob.glob(os.path.join(dataset_trend, "*.tif"))
tiff_2024_files = [f for f in tiff_trend_files if "2024" in os.path.basename(f)]
tiff_2023_files = [f for f in tiff_trend_files if "2025" in os.path.basename(f)]

sectors['savi_2024'] = mean_savi_per_sector(tiff_2024_files)
sectors['savi_2023'] = mean_savi_per_sector(tiff_2023_files)

# ----------------------------
# 6️⃣ Dynamic color scale
# ----------------------------
valid_savi = [v for v in sectors['current_savi'] if not np.isnan(v)]
savi_min = min(valid_savi)
savi_max = max(valid_savi)

# Create a green gradient colormap
colormap = linear.YlGn_09.scale(savi_min, savi_max)
colormap.caption = 'Vegetation Index (Relative 0–10)'

# ----------------------------
# 7️⃣ Create Folium map
# ----------------------------
m = folium.Map(location=[30.7333, 76.7794], zoom_start=13, tiles='cartodbpositron', control_scale=True)

# ----------------------------
# 8️⃣ Add sectors with popups and dynamic color
# ----------------------------
for idx, row in sectors.iterrows():
    popup_html = f"""
    <b>Sector:</b> {row['name']}<br>
    <b>Current Index:</b> {row['current_savi']:.2f}<br>
    <b>2024 Index:</b> {row['savi_2024']:.2f}<br>
    <b>2023 Index:</b> {row['savi_2023']:.2f}
    """
    
    folium.GeoJson(
        row['geometry'],
        style_function=lambda feature, s=row['current_savi']: {
            'fillColor': colormap(s),
            'color': 'black',
            'weight': 2,
            'fillOpacity': 0.7
        },
        highlight_function=lambda x: {
            'weight': 4,
            'color': 'blue',
            'fillOpacity': 0.9
        },
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=folium.Tooltip(f"{row['name']}")
    ).add_to(m)

# ----------------------------
# 9️⃣ Add explanation/info box on left
# ----------------------------
info_box_html = """
<div style="
    position: fixed;
    top: 100px;
    left: 10px;
    width: 300px;
    height: 450px;
    z-index: 9999;
    font-size: 14px;
    background-color: white;
    border:2px solid grey;
    padding: 10px;
    overflow: auto;
">
<b>Chandigarh sector-wise Vegetation Map</b><br><br>

- <b>Data: HLSS30 v2.0</b> (NASA LP DAAC)<br>
- Map colors are based on <b>raw satellite index values</b> (higher value → more vegetation)<br><br>

<b>Color Categories (Relative for simple understanding):</b><br>
<i style="background:#edf2d7;width:18px;height:18px;float:left;margin-right:5px;"></i> 0 - 6 : Low / Sparse Vegetation<br>
<i style="background:#66c2a5;width:18px;height:18px;float:left;margin-right:5px;"></i> 7 - 8 : Moderate Vegetation<br>
<i style="background:#006400;width:18px;height:18px;float:left;margin-right:5px;"></i> 9 - 10 : Dense / High Vegetation<br><br>

<b>Interactivity:</b><br>
- <b>Hover:</b> Sector name<br>
- <b>Click:</b> Sector name + Current index + 2024 index + 2023 index<br><br>


<i>Note:</i> Values are <b>not exact SAVI</b>. The Legend shows actual <b>TIFF values</b> from the dataset.
</div>
"""
m.get_root().html.add_child(folium.Element(info_box_html))

planner_box_html = """
<div style="
    position: fixed;
    top: 100px;
    right: 10px;
    width: 350px;
    height: 500px;
    z-index: 9999;
    font-size: 14px;
    background-color: white;
    border:2px solid grey;
    padding: 10px;
    overflow: auto;
">
<b style="font-size:16px; color:black;">Suggestions for Planner :</b><br><br>

<div style="font-size:14px; line-height:1.4;">
    <b style="color:black; font-size:15px;">1. Low / Sparse Vegetation</b><br><br>

    <b style="color:black;">975 - 1200</b><br>
    <br>
    <ul>
        <li><span style="text-decoration:underline; color:black;"><b>Current situation:</b></span> Open spaces are mostly barren or paved. Minimal shade, poor micro-climate, dusty environments. Residents experience harsh summers with little relief.</li>
        <li><span style="text-decoration:underline; color:black;"><b>Actions Needed:</b></span> Launch emergency greening drives with fast-growing native trees (e.g., neem, jamun, amaltas). Convert vacant/barren plots into community gardens and pocket parks. Promote green roofs and vertical gardens in residential and commercial complexes. Introduce urban composting to support soil fertility.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If act:</b></span> Drastic improvement in air quality and thermal comfort. Community spaces encourage social interaction and mental well-being. Early investments reduce public health costs linked to heat stress and pollution.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If ignored:</b></span> Heat island effect intensifies, making sectors uncomfortable and unhealthy. Dust storms and soil erosion worsen. Livability and property values decline.</li>
    </ul>

    <br><b style="color:black;">1200 - 1424</b><br>
    <br>
    <ul>
        <li><span style="text-decoration:underline; color:black;"><b>Current situation:</b></span> Some green cover present, but fragmented and scattered. Streets and residential areas lack continuous shade. Biodiversity presence is weak due to isolation of patches.</li>
        <li><span style="text-decoration:underline; color:black;"><b>Actions Needed:</b></span> Create urban biodiversity corridors by connecting scattered green patches. Plant avenue trees along roads, walkways, and cycle tracks. Develop neighborhood-level green belts for connectivity. Encourage schools/colleges to adopt green patches.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If act:</b></span> Continuous shade corridors reduce walking/cycling discomfort. Biodiversity flourishes due to connected habitats. Encourages non-motorized transport → reduces traffic pollution.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If ignored:</b></span> Green cover remains fragmented → weak ecological balance. Roads remain heat-prone and unsafe for pedestrians. City misses chance for integrated biodiversity planning.</li>
    </ul>

    <br><b style="color:black;">1424 - 1649</b><br>
    <br>
    <ul>
        <li><span style="text-decoration:underline; color:black;"><b>Current situation:</b></span> Visible greenery, but dominated by lawns and small shrubs. Trees are sparse; weak canopy cover. Water-intensive landscapes (lawns) strain resources.</li>
        <li><span style="text-decoration:underline; color:black;"><b>Actions Needed:</b></span> Replace lawns with dense native tree plantations. Develop mini-urban forests on public land (Miyawaki-style plantations). Link vegetation with rainwater harvesting systems for sustainability. Promote fruit trees to support food security.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If act:</b></span> Stronger carbon capture and cooling effect. Enhanced groundwater recharge and reduced runoff. Healthier diets from locally grown fruit trees.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If ignored:</b></span> Water shortages from lawn irrigation. Continued vulnerability to floods/heat. Limited contribution to climate resilience.</li>
    </ul>
</div>

<br>
<div style="font-size:14px; line-height:1.4;">
    <b style="color:black; font-size:15px;">2. Moderate Vegetation</b><br><br>

    <b style="color:black;">1649 - 1874</b><br>
    <br>
    <ul>
        <li><span style="text-decoration:underline; color:black;"><b>Current situation:</b></span> Good vegetation in many areas, but patchy across sectors. Tree cover exists but unevenly distributed. Rooftops and unused spaces remain underutilized.</li>
        <li><span style="text-decoration:underline; color:black;"><b>Actions Needed:</b></span> Develop multi-layer vegetation systems (trees + shrubs + ground cover). Encourage rooftop vegetable gardens and orchards. Establish urban green clubs for maintenance and awareness. Use GIS mapping to identify under-green sub-sectors for intervention.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If act:</b></span> More balanced green distribution, reducing sector disparities. Urban farming improves nutrition and food resilience. Residents gain ownership of greenery → better long-term care.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If ignored:</b></span> Some areas thrive, but others remain exposed → urban inequality. Community health benefits remain localized, not city-wide. Slow stagnation of greening momentum.</li>
    </ul>

    <br><b style="color:black;">1874 - 2099</b><br>
    <br>
    <ul>
        <li><span style="text-decoration:underline; color:black;"><b>Current situation:</b></span> Strong greenery, with parks and tree-lined roads. Better air quality, cooler temperatures, and healthier lifestyles. High recreational and social value.</li>
        <li><span style="text-decoration:underline; color:black;"><b>Actions Needed:</b></span> Protect against urban encroachment or overuse. Establish eco-parks and thematic gardens (herbal, butterfly, medicinal). Introduce pollinator-friendly landscapes to strengthen ecosystems. Strengthen waste management and composting for soil health.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If act:</b></span> Boosts biodiversity and eco-tourism potential. Improves mental and physical health of citizens. Makes Chandigarh a model “green livable city.”</li>
        <li><span style="text-decoration:underline; color:black;"><b>If ignored:</b></span> Risk of overuse → litter, soil compaction, biodiversity decline. Gradual encroachment reduces long-term benefits.</li>
    </ul>

    <br><b style="color:black;">2099 - 2324</b><br>
    <br>
    <ul>
        <li><span style="text-decoration:underline; color:black;"><b>Current situation:</b></span> Continuous green canopy and strong ecological health. Excellent air purification and micro-climate regulation. Residents enjoy high quality of life.</li>
        <li><span style="text-decoration:underline; color:black;"><b>Actions Needed:</b></span> Conduct tree census to monitor growth and diversity. Implement citizen stewardship programs. Invest in smart irrigation and monitoring systems (sensors, IoT). Declare as conservation priority zones.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If act:</b></span> Long-term ecosystem stability and climate resilience. Becomes national model for urban forest management. Residents develop pride and ownership in greenery.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If ignored:</b></span> Neglect and unmanaged growth may cause decline. Encroachment pressures increase.</li>
    </ul>
</div>

<br>
<div style="font-size:14px; line-height:1.4;">
    <b style="color:black; font-size:15px;">3. Dense / High Vegetation</b><br><br>

    <b style="color:black;">2324 - 2548</b><br>
    <br>
    <ul>
        <li><span style="text-decoration:underline; color:black;"><b>Current situation:</b></span> Rich ecosystems with diverse flora and fauna. Excellent canopy and environmental services. Rare example of urban-natural balance.</li>
        <li><span style="text-decoration:underline; color:black;"><b>Actions Needed:</b></span> Showcase as Model Green Sectors for replication citywide. Integrate eco-education in schools using these sectors. Build smart water systems (treated wastewater reuse for irrigation). Promote urban farming and herbal medicine plantations.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If act:</b></span> Creates replicable best-practice models. Builds strong community eco-culture. Sectors become climate-positive urban zones.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If ignored:</b></span> Neglect can turn vibrant spaces into underutilized ones. Chandigarh misses opportunity to lead by example.</li>
    </ul>

    <br><b style="color:black;">2548 - 2773</b><br>
    <br>
    <ul>
        <li><span style="text-decoration:underline; color:black;"><b>Current situation:</b></span> Exceptional greenery—rare urban green jewels. Strong biodiversity, excellent micro-climate regulation. High ecological, cultural, and economic value.</li>
        <li><span style="text-decoration:underline; color:black;"><b>Actions Needed:</b></span> Protect as Urban Green Heritage Zones under strict conservation laws. Integrate into carbon credit and climate finance projects. Build eco-tourism circuits (guided walks, bird-watching). Monitor with NASA + IoT data for real-time conservation tracking.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If act:</b></span> Chandigarh gains global recognition as climate-resilient city. Generates economic returns from carbon and eco-tourism. Long-term intergenerational benefits.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If ignored:</b></span> Irreversible degradation of city's best ecological assets. Loss of biodiversity and heritage.</li>
    </ul>

    <br><b style="color:black;">2773 onwards</b><br>
    <br>
    <ul>
        <li><span style="text-decoration:underline; color:black;"><b>Current situation:</b></span> Represents Chandigarh's richest green belts and ecological hotspots. Thick tree canopies act as carbon sinks, air purifiers, and temperature regulators. Supports biodiversity, groundwater recharge, and urban micro-climates. Provides mental & physical well-being spaces for citizens.</li>
        <li><span style="text-decoration:underline; color:black;"><b>Actions Needed:</b></span> Enforce strict legal protection against construction & encroachment. Build ecological corridors connecting dense zones to other green areas. Develop biodiversity parks for education, research, and eco-tourism. Engage communities in citizen stewardship and awareness programs. Monitor carbon capture, biodiversity health, and water recharge regularly.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If act:</b></span> City becomes climate resilient with cleaner air and cooler summers. Chandigarh could emerge as a global model of urban sustainability. Citizens gain better quality of life with shaded, natural spaces. Biodiversity thrives, strengthening pollination and ecosystems.</li>
        <li><span style="text-decoration:underline; color:black;"><b>If ignored:</b></span> Encroachment and deforestation slowly degrade these zones. Loss of carbon sink capacity worsens heat, air pollution, and flooding. Biodiversity decline disrupts natural cycles (e.g., pollination, groundwater). Once lost, these ecosystems are almost impossible to restore.</li>
    </ul>
</div>

</div>
"""
m.get_root().html.add_child(folium.Element(planner_box_html))


# ----------------------------
# 10️⃣ Add dynamic colormap legend
# ----------------------------
colormap.add_to(m)

# ----------------------------
# 11️⃣ Save map
# ----------------------------


m.save("chandigarh_green_dynamic.html")
print("✅ Map saved! Open 'chandigarh_green_dynamic.html' in your browser to view it.")