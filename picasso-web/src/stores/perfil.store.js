import { defineStore } from 'pinia'

import * as picasso from '@/services/picasso.js'

// La sucursal que se está viendo (administración y propietarios): una sola para
// toda la app, para que Panel, Folios, Finanzas y Reportes muestren lo mismo.
const LLAVE = 'picasso.sucursal'
function leerVista() {
  try {
    return localStorage.getItem(LLAVE) || ''
  } catch {
    return ''
  }
}

/** Quién usa la app (puesto y sucursal) y las sucursales, leídos una vez. */
export const usePerfilStore = defineStore('perfil', {
  state: () => ({ perfil: null, sucursales: [], cargando: null, vista: leerVista() }),
  getters: {
    rol: (s) => s.perfil?.rol ?? null,
    esPersonal: (s) => ['gerente', 'ama_llaves'].includes(s.perfil?.rol),
    esGerente: (s) => s.perfil?.rol === 'gerente',
    esAma: (s) => s.perfil?.rol === 'ama_llaves',
    veTodas: (s) => ['propietario', 'admin'].includes(s.perfil?.rol),
    esAdmin: (s) => s.perfil?.rol === 'admin',
    miSucursal: (s) => s.sucursales.find((x) => x.id === s.perfil?.sucursal_id) ?? null,
    /** La sucursal elegida arriba (null = todas). Solo cuenta para quien ve todas. */
    sucursalVista(s) {
      if (!this.veTodas || !s.vista) return null
      return s.sucursales.find((x) => String(x.id) === String(s.vista)) ?? null
    },
    /** Para filtrar en la API: el id elegido, o '' si son todas. */
    filtroSucursal() {
      return this.sucursalVista ? String(this.sucursalVista.id) : ''
    },
  },
  actions: {
    cargar(forzar = false) {
      if (this.perfil && !forzar) return Promise.resolve(this.perfil)
      if (!this.cargando) {
        this.cargando = Promise.all([picasso.perfil(), picasso.sucursales()])
          .then(([perfil, sucursales]) => {
            this.perfil = perfil
            this.sucursales = sucursales
            return perfil
          })
          .finally(() => {
            this.cargando = null
          })
      }
      return this.cargando
    },
    sucursal(id) {
      return this.sucursales.find((x) => x.id === Number(id)) ?? null
    },
    /** Cambia la sucursal que se ve en toda la app ('' = todas). */
    elegir(id) {
      this.vista = id ? String(id) : ''
      try {
        if (this.vista) localStorage.setItem(LLAVE, this.vista)
        else localStorage.removeItem(LLAVE)
      } catch {
        // sin almacenamiento: vale para esta sesión
      }
    },
    limpiar() {
      this.elegir('')
      this.$reset()
    },
  },
})
