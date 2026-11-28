/** A dollar quote from dolarapi.com: `casa` is the stable key (oficial, blue,
 * mep, ...) used for the selection, `venta` the selling value applied to the
 * ARS→USD conversion. */
export interface DollarQuote {
  casa: string;
  nombre: string;
  venta: number;
  fechaActualizacion: string;
}
