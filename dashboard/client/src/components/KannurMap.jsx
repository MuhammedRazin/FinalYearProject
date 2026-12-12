import { useEffect, useRef } from 'react';
import L from 'leaflet';
import { STRESS_COLORS } from '../constants.js';

const KANNUR_CENTER = [12.03, 75.45];

/**
 * Interactive Leaflet map rendering all sampled cropland points on a canvas layer.
 * Clicking a marker selects that point; clicking anywhere on the map triggers
 * a nearest-point coordinate lookup.
 */
export default function KannurMap({
  points,
  layerMode,
  selectedPoint,
  clickedCoords,
  onSelectPoint,
  onMapClick,
}) {
  const selectedPointId = selectedPoint?.point_id ?? null;
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const pointsLayerRef = useRef(null);
  const highlightLayerRef = useRef(null);
  const canvasRendererRef = useRef(null);
  const callbacksRef = useRef({ onSelectPoint, onMapClick });

  callbacksRef.current = { onSelectPoint, onMapClick };

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: KANNUR_CENTER,
      zoom: 10,
      preferCanvas: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map);

    canvasRendererRef.current = L.canvas({ padding: 0.5 });
    pointsLayerRef.current = L.layerGroup().addTo(map);
    highlightLayerRef.current = L.layerGroup().addTo(map);

    map.on('click', (e) => {
      callbacksRef.current.onMapClick(e.latlng.lat, e.latlng.lng);
    });

    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const layer = pointsLayerRef.current;
    const renderer = canvasRendererRef.current;
    if (!layer || !renderer) return;

    layer.clearLayers();
    for (const pt of points) {
      const cls = layerMode === 'observed' ? pt.class_obs : pt.class_pred;
      const color = STRESS_COLORS[cls] || '#64748b';
      const isSelected = pt.point_id === selectedPointId;

      const marker = L.circleMarker([pt.lat, pt.lon], {
        renderer,
        radius: isSelected ? 7 : 4.2,
        color: pt.low_confidence ? '#0f172a' : color,
        weight: isSelected ? 2.5 : pt.low_confidence ? 1.5 : 0.8,
        fillColor: color,
        fillOpacity: 0.85,
      });

      marker.on('click', (e) => {
        L.DomEvent.stopPropagation(e);
        callbacksRef.current.onSelectPoint(pt.point_id);
      });

      marker.bindTooltip(
        `Point #${pt.point_id} · ${cls}${pt.low_confidence ? ' (Low conf.)' : ''}`,
        { direction: 'top' },
      );

      marker.addTo(layer);
    }
  }, [points, layerMode, selectedPointId]);

  useEffect(() => {
    const hl = highlightLayerRef.current;
    if (!hl) return;
    hl.clearLayers();

    const selected = selectedPoint || points.find((p) => p.point_id === selectedPointId);
    if (selected) {
      L.circleMarker([selected.lat, selected.lon], {
        radius: 10,
        color: '#1d4ed8',
        weight: 2.5,
        fillOpacity: 0,
      })
        .bindTooltip(`Selected point #${selected.point_id}`, { direction: 'top' })
        .addTo(hl);
    }

    if (clickedCoords) {
      L.circleMarker([clickedCoords.lat, clickedCoords.lon], {
        radius: 6,
        color: '#ffffff',
        weight: 2,
        fillColor: '#1d4ed8',
        fillOpacity: 1,
      })
        .bindTooltip(
          `Clicked (${clickedCoords.lat.toFixed(4)}, ${clickedCoords.lon.toFixed(4)})`,
          { direction: 'top' },
        )
        .addTo(hl);
    }
  }, [points, selectedPoint, selectedPointId, clickedCoords]);

  return (
    <div className="map-wrapper">
      <div ref={containerRef} className="map-canvas" />
      <div className="map-legend">
        <div className="legend-title">Stress Class (NDMI)</div>
        <div className="legend-row"><span className="dot dot-low" /> Low (&ge; 0.20)</div>
        <div className="legend-row"><span className="dot dot-mod" /> Moderate (0.00–0.20)</div>
        <div className="legend-row"><span className="dot dot-high" /> High (&lt; 0.00)</div>
        <div className="legend-row"><span className="dot dot-lc" /> Dark ring = Low confidence</div>
      </div>
    </div>
  );
}
