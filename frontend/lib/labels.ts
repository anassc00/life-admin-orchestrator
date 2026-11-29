/** Spanish presentation labels; API values remain stable. */
const labels: Record<string, string> = {
  fixed_parity: "Paridad 1:1", legacy_exchange_rate: "Tasa histórica", binance: "Binance",
  "USDT/VES/BUY": "USDT/VES · compra", "USDT/VES/SELL": "USDT/VES · venta",
  cash: "Efectivo", bank: "Banco", wallet: "Billetera",
  exchange_out: "Salida por intercambio", exchange_in: "Entrada por intercambio",
  income: "Ingreso", expense: "Gasto", exchange: "Intercambio",
  savings: "Ahorros", savings_withdrawal: "Retiro de ahorros",
  salary: "Sueldo", professional_fees: "Honorarios profesionales", other_payments: "Otros pagos",
  monthly: "Mensual", biweekly: "Quincenal", reserve: "Reserva", other: "Otro",
  bcv: "BCV", bcv_usd: "BCV dólar", bcv_eur: "BCV euro",
  binance_buy: "Binance · compra", binance_sell: "Binance · venta",
  binance_p2p_buy: "Binance P2P · compra", binance_p2p_sell: "Binance P2P · venta",
  success: "Disponible", error: "No disponible", unknown: "Sin referencia",
  usd_base: "Base en USD", fixed_1_1: "Paridad 1:1",
};
export function label(value: string): string {
  return labels[value] ?? value;
}
