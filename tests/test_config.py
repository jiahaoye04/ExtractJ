import os

from extractj import temas
from extractj.config import Configuracion, interfaz_por_defecto
from tests import comun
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


CONFIG_V5 = {
    **CONFIG_V4,
    "version": 5,
    "tema": "claro",
    "favoritos": [{**CONFIG_V4["favoritos"][0], "nombre_carpeta": "Revision{EXT}"}],
    "recientes": [{**CONFIG_V4["recientes"][0], "nombre_carpeta": "Mia",
                   "destino": r"C:\destino\Mia"}, CONFIG_V4["recientes"][1]],
    "interfaz": {
        "orden": {"devolver": {"columna": "fichero", "inverso": True},
                  "actualizar": {"columna": "via", "inverso": False}},
        "diferencias_abierto": False, "ignorar_espacios": False,
        "reparto": {"devolver": 0.5}, "tamanos": {"principal": [1200, 800]}},
}


class Migracion(CasoTemporal):

    def test_v5_se_abre_sin_perder_nada(self):
        self.poner_config(CONFIG_V5)
        cfg = Configuracion()
        self.assertEqual(cfg.tema, "claro")
        self.assertEqual(cfg.favoritos, CONFIG_V5["favoritos"])
        self.assertEqual(cfg.recientes[0]["nombre_carpeta"], "Mia")
        self.assertEqual(cfg.recientes[0]["destino"], r"C:\destino\Mia")
        self.assertEqual(cfg.historial, CONFIG_V5["historial"])
        antes = CONFIG_V5["interfaz"]
        for clave in ("orden", "diferencias_abierto", "ignorar_espacios", "reparto"):
            self.assertEqual(cfg.interfaz[clave], antes[clave], clave)

        cfg.guardar()
        datos = self.leer_config()
        self.assertEqual(datos["version"], 10)
        self.assertNotIn("tamanos", datos["interfaz"])
        self.assertIsNone(datos["interfaz"]["ventana"])
        self.assertEqual(datos["tema_propio"], temas.SEMILLAS_DE_FABRICA)
        for clave in set(CONFIG_V5) - {"version", "interfaz", "recientes"}:
            self.assertEqual(datos[clave], CONFIG_V5[clave], clave)

    def test_v8_los_ignorados_son_de_devolver(self):
        viejo = {"nombre": "Nuevo.java", "ruta": "C:\\r\\src\\Nuevo.java", "fecha": "01/12/2026"}
        self.poner_config({"version": 8, "ignorados": [
            viejo, {**viejo, "en": "actualizar"}, {**viejo, "en": "inventada"}, {"nombre": " "}, 3]})
        cfg = Configuracion()
        self.assertEqual(cfg.ignorados, [{**viejo, "en": en} for en in (
            "devolver", "actualizar", "devolver")])
        cfg.guardar()
        self.assertEqual(Configuracion().ignorados, cfg.ignorados)

    def test_v9_el_reparto_del_alto_no_pasa_al_ancho(self):
        self.poner_config({"version": 9, "interfaz": {
            "diferencias_abierto": True, "ignorar_espacios": False, "reparto": {"devolver": 0.7}}})
        cfg = Configuracion()
        self.assertEqual((cfg.interfaz["reparto"], cfg.interfaz["reparto_ancho"]), ({"devolver": 0.7}, {}))
        self.assertEqual(cfg.interfaz["diferencias_vista"], "linea")
        cfg.interfaz.update(diferencias_vista="lados", reparto_ancho={"actualizar": 0.3})
        cfg.guardar()
        otra = Configuracion().interfaz
        self.assertEqual(otra, cfg.interfaz)
        self.assertEqual(otra["reparto"], {"devolver": 0.7})

    def test_v6_ida_y_vuelta(self):
        cfg = Configuracion()
        cfg.tema = "propio"
        cfg.tema_propio = {"base": "claro", "acento": "#aa3366", "tinte": "#112233"}
        cfg.interfaz.update(ventana=[-1200, 40, 1100, 800], maximizada=True)
        self.assertEqual(cfg.guardar(), "")
        otra = Configuracion()
        self.assertEqual(vars(otra), vars(cfg))

    def test_tema_desconocido_es_sistema(self):
        for tema in ("inventado", 7, None, ["claro"]):
            self.poner_config({"tema": tema})
            self.assertEqual(Configuracion().tema, "sistema")

    def test_config_ilegible_se_aparta_antes_de_pisarlo(self):
        ruta = os.path.join(comun.PROGRAMA, "config.json")
        comun.escribir(ruta, '{"favoritos": [')
        Configuracion().guardar()
        self.assertEqual(comun.leer(os.path.join(comun.PROGRAMA, "config.estropeado.json")),
                         b'{"favoritos": [')
        self.assertEqual(self.leer_config()["version"], 10)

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
        self.assertEqual(datos["version"], 10)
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
            "reparto": {"devolver": 7, "actualizar": 0.4}, "reparto_ancho": [0.3],
            "diferencias_vista": ["linea"],
            "ventana": [0, 0, "a", 600], "maximizada": 1}})
        interfaz = Configuracion().interfaz
        self.assertEqual(interfaz["orden"]["devolver"],
                         {"columna": "estado", "inverso": False})
        self.assertEqual(interfaz["orden"]["actualizar"], {"columna": "via", "inverso": True})
        self.assertTrue(interfaz["diferencias_abierto"])
        self.assertFalse(interfaz["ignorar_espacios"])
        self.assertEqual(interfaz["reparto"], {"actualizar": 0.4})
        self.assertEqual((interfaz["reparto_ancho"], interfaz["diferencias_vista"]), ({}, "linea"))
        self.assertIsNone(interfaz["ventana"])
        self.assertFalse(interfaz["maximizada"])

    def test_la_configuracion_de_pruebas_es_la_temporal(self):
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertNotEqual(os.path.normcase(os.path.dirname(Configuracion().ruta)),
                            os.path.normcase(raiz))
