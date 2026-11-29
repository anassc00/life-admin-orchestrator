window.financeLabel = value => ({
  cash: 'Efectivo', bank: 'Banco', wallet: 'Billetera',
  income: 'Ingreso', expense: 'Gasto', exchange: 'Intercambio', savings: 'Ahorro',
  salary: 'Sueldo', professional_fees: 'Honorarios profesionales', other_payments: 'Otros pagos',
  monthly: 'Mensual', biweekly: 'Quincenal', reserve: 'Reserva', other: 'Otro',
  bcv: 'BCV', binance: 'Binance', fixed_parity: 'Paridad 1:1', legacy_exchange_rate: 'Tasa histórica',
  'USDT/VES/BUY': 'USDT/VES · compra', 'USDT/VES/SELL': 'USDT/VES · venta'
}[value] ?? value);
