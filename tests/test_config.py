import os

from extractj.config import Configuracion, interfaz_por_defecto
from tests.comun import CasoTemporal

CONFIG_V4 = {
    "version": 4,
    "extension": ".java",
    "destino": "C:\\destino",
    "abrir_al_terminar": False,
    "sustituir_al_cargar": True,
    "max_recientes": 5,
    "max_guardados": 2,
    "carpeta_guardados": "C:\\copias",
    "filtro_modo": "empieza",
    "tema": "oscuro",
    "raices_busqueda": ["C:\\proyecto\\src"],
    "constante_base": "C:\\base",
    "constante_nombre": "ConstanteJAVA",
    "devoluciones_dias": 9,
    "devoluciones_max": 12,
    "favoritos": [{"nombre": "Mi favorito", "rutas": [
        {"ruta": "C:\\proyecto\\src\\a", "extensiones": [".java", ".jsp"],
         "filtros": {"min_kb": 1.5, "max_kb": None, "contiene": "page",
                     "azar_modo": "numero", "azar_valor": 3},
         "subcarpetas": False}]}],
    "recientes": [
        {"rutas": [{"ruta": "C:\\proyecto\\src\\b", "extensiones": [], "filtros": {},
                    "subcarpetas": True}],
         "guardado": {"carpeta": "C:\\copias\\x", "fecha": "01/12/2026 10:00", "total": 4}},
        {"tipo": "actualizacion",
         "rutas": [{"ruta": "C:\\base\\ConstanteJAVA", "extensiones": [], "filtros": {}}]}],
    "historial": [{"fecha": "01/12/2026", "hora": "10:00:00", "extension": ".java",
                   "total": 4, "origen": "C:\\a", "origenes": ["C:\\a"],
                   "destino": "C:\\destino\\CopiaJAVA"}],
}


class MigracionV5(CasoTemporal):

    def test_v4_se_abre_sin_perder_nada(self):
        self.poner_config(CONFIG_V4)
        cfg = Configuracion()
        for clave in ("extension", "destino", "abrir_al_terminar", "sustituir_al_cargar",
                      "max_recientes", "max_guardados", "carpeta_guardados", "filtro_modo",
                      "tema", "raices_busqueda", "constante_base", "constante_nombre",
                      "devoluciones_dias", "devoluciones_max", "historial"):
            self.assertEqual(getattr(cfg, clave), CONFIG_V4[clave], clave)
        self.assertEqual(cfg.favoritos[0]["nombre"], "Mi favorito")
        self.assertEqual(cfg.favoritos[0]["rutas"], CONFIG_V4["favoritos"][0]["rutas"])
        self.assertEqual(cfg.recientes[0]["guardado"], CONFIG_V4["recientes"][0]["guardado"])
        self.assertEqual(cfg.recientes[1]["tipo"], "actualizacion")

    def test_v4_gana_nombre_de_carpeta_e_interfaz(self):
        self.poner_config(CONFIG_V4)
        cfg = Configuracion()
        for grupo in cfg.favoritos + cfg.recientes:
            self.assertEqual(grupo["nombre_carpeta"], "")
        self.assertEqual(cfg.interfaz, interfaz_por_defecto())

        cfg.guardar()
        datos = self.leer_config()
        self.assertEqual(datos["version"], 5)
        self.assertEqual(datos["interfaz"], interfaz_por_defecto())
        self.assertEqual(datos["favoritos"][0]["nombre_carpeta"], "")

    def test_formatos_mas_viejos(self):
        self.poner_config({"extension": ".py", "favoritos": [
            "C:\\suelta", {"ruta": "C:\\uno", "extension": ".java", "nombre": "Uno"}]})
        cfg = Configuracion()
        self.assertEqual([g["nombre"] for g in cfg.favoritos], ["C:\\suelta", "Uno"])
        self.assertTrue(all(g["nombre_carpeta"] == "" for g in cfg.favoritos))

    def test_interfaz_estropeada_no_rompe(self):
        self.poner_config({"version": 5, "interfaz": {
            "orden": {"devolver": {"columna": "inventada"},
                      "actualizar": {"columna": "via", "inverso": True}},
            "diferencias_abierto": "si", "ignorar_espacios": False,
            "reparto": {"devolver": 7, "actualizar": 0.4},
            "tamanos": {"devolver": [1200, 800], "historial": ["a", 2], "otra": [1, 1]}}})
        interfaz = Configuracion().interfaz
        self.assertEqual(interfaz["orden"]["devolver"],
                         {"columna": "estado", "inverso": False})
        self.assertEqual(interfaz["orden"]["actualizar"], {"columna": "via", "inverso": True})
        self.assertTrue(interfaz["diferencias_abierto"])
        self.assertFalse(interfaz["ignorar_espacios"])
        self.assertEqual(interfaz["reparto"], {"actualizar": 0.4})
        self.assertEqual(interfaz["tamanos"], {"devolver": [1200, 800]})

    def test_la_configuracion_de_pruebas_es_la_temporal(self):
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertNotEqual(os.path.normcase(os.path.dirname(Configuracion().ruta)),
                            os.path.normcase(raiz))
