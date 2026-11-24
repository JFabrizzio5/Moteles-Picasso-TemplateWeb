// Un color fijo por sucursal, para reconocerla de un vistazo en toda la app.
// Ninguno es rojo ni verde: esos dicen «falla» y «bien».
const COLORES = ['#2563eb', '#0f766e', '#b45309', '#7c3aed', '#be185d', '#0369a1']

/** Color de la sucursal según su lugar (por id), estable entre pantallas. */
export function colorSucursal(id, sucursales) {
  const orden = [...sucursales].map((s) => s.id).sort((a, b) => a - b)
  const i = orden.indexOf(Number(id))
  return i < 0 ? 'var(--texto)' : COLORES[i % COLORES.length]
}
