import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer, useMapEvents } from "react-leaflet";
import { useClusters } from "../viewmodels/useClusters";

const INITIAL_CENTER: [number, number] = [31.0, 113.0]; // roughly central across the 5 seed cities
const INITIAL_ZOOM = 5;

function boundsRadius(count: number): number {
  // sqrt scaling so circle area (not radius) grows roughly with point count
  return Math.min(40, 4 + Math.sqrt(count));
}

function ClusterLayer({ onBoundsChange }: { onBoundsChange: ReturnType<typeof useClusters>["onBoundsChange"] }) {
  const map = useMapEvents({
    moveend: () => {
      const b = map.getBounds();
      onBoundsChange(
        {
          min_lat: b.getSouth(),
          min_lng: b.getWest(),
          max_lat: b.getNorth(),
          max_lng: b.getEast(),
        },
        map.getZoom()
      );
    },
  });

  useEffect(() => {
    const b = map.getBounds();
    onBoundsChange(
      {
        min_lat: b.getSouth(),
        min_lng: b.getWest(),
        max_lat: b.getNorth(),
        max_lng: b.getEast(),
      },
      map.getZoom()
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return null;
}

export default function MapView() {
  const { clusters, loading, error, onBoundsChange } = useClusters();

  return (
    <div className="page">
      <h1>商户房源地图</h1>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {loading && <p>Loading clusters…</p>}
      <MapContainer center={INITIAL_CENTER} zoom={INITIAL_ZOOM} style={{ height: "600px", width: "100%" }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <ClusterLayer onBoundsChange={onBoundsChange} />
        {clusters.map((c, i) => (
          <CircleMarker key={i} center={[c.lat, c.lng]} radius={boundsRadius(c.count)} pathOptions={{ color: "#1d4ed8" }}>
            <Popup>{c.count} site applications</Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}
