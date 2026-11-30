import { useEffect, useMemo, useState } from "react";
import { AppState, Pressable, Text, View } from "react-native";
import { getMarketRates } from "@/lib/api/client";
import type { MarketRate } from "@/lib/api/types";
import { colors as c } from "@/lib/theme/tokens";

function rateTitle(rate: MarketRate): string {
  if (rate.source === "bcv") return rate.currency_pair === "EUR/VES" ? "BCV · EUR/VES" : "BCV · USD/VES";
  return rate.currency_pair.endsWith("/BUY") ? "Binance · compra" : "Binance · venta";
}

function rateValue(rate: MarketRate): string {
  if (rate.status !== "success" || rate.rate === null) return "Sin dato";
  return `${Number(rate.rate).toLocaleString("es-VE", { maximumFractionDigits: 4 })} Bs`;
}

export function RateTicker() {
  const [rates, setRates] = useState<MarketRate[]>([]);
  const [index, setIndex] = useState(0);
  const [error, setError] = useState(false);
  useEffect(() => {
    let active = true;
    let loading = false;
    const refresh = async () => {
      if (loading) return;
      loading = true;
      try {
        const latest = await getMarketRates();
        if (active) { setRates(latest); setError(false); }
      } catch { if (active) setError(true); }
      finally { loading = false; }
    };
    void refresh();
    const timer = setInterval(() => { if (AppState.currentState === "active") void refresh(); }, 60 * 1000);
    const listener = AppState.addEventListener("change", state => { if (state === "active") void refresh(); });
    return () => { active = false; clearInterval(timer); listener.remove(); };
  }, []);

  const ordered = useMemo(() => {
    const rank = (rate: MarketRate) => rate.currency_pair === "USD/VES" ? 0
      : rate.currency_pair === "EUR/VES" ? 1
      : rate.currency_pair.endsWith("/BUY") ? 2
      : rate.currency_pair.endsWith("/SELL") ? 3 : 4;
    return [...rates].sort((a, b) => rank(a) - rank(b));
  }, [rates]);
  useEffect(() => {
    if (ordered.length < 2) return;
    const timer = setInterval(() => setIndex(current => (current + 1) % ordered.length), 3500);
    return () => clearInterval(timer);
  }, [ordered.length]);

  const current = ordered.length ? ordered[index % ordered.length] : null;
  const binance = current?.source === "binance";
  return (
    <Pressable accessibilityRole="button"
      accessibilityLabel={current ? `${rateTitle(current)}: ${rateValue(current)}. Pulsa para cambiar la tasa.` : "Tasas de referencia en carga"}
      onPress={() => ordered.length > 1 && setIndex(value => (value + 1) % ordered.length)}
      style={{ minWidth: 116, maxWidth: 144, height: 42, paddingHorizontal: 8, backgroundColor: c.bg1, borderRadius: 10, flexDirection: "row", alignItems: "center", justifyContent: "center" }}>
      {binance ? <View style={{ width: 20, height: 20, alignItems: "center", justifyContent: "center", marginRight: 5 }}>
        <View style={{ width: 11, height: 11, backgroundColor: "#F3BA2F", transform: [{ rotate: "45deg" }] }} />
        <Text style={{ color: "#260F1D", fontSize: 8, fontWeight: "900", position: "absolute" }}>B</Text>
      </View> : <View style={{ width: 20, height: 20, borderWidth: 1.5, borderColor: c.primaryLight, borderRadius: 11, alignItems: "center", justifyContent: "center", marginRight: 5 }}>
        <Text style={{ color: c.primaryLight, fontSize: 13, fontWeight: "800" }}>
          {current?.currency_pair === "EUR/VES" ? "€" : "$"}
        </Text>
      </View>}
      <View style={{ flexShrink: 1 }}>
        <Text numberOfLines={1} style={{ color: binance ? "#F3BA2F" : c.primaryLight, fontSize: 9, fontWeight: "700" }}>
          {current ? rateTitle(current) : error ? "Tasas sin conexión" : "Cargando tasas"}
        </Text>
        <Text numberOfLines={1} style={{ color: c.textWhite, fontSize: 11, fontWeight: "600" }}>
          {current ? rateValue(current) : "···"}
        </Text>
      </View>
    </Pressable>
  );
}
