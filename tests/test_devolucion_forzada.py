"""Devolución forzada (crear lo que no está en el origen), ignorar problemas y
deshacer lo creado. Por el Puente y sin ventana."""

import os
import threading
from unittest import mock

from extractj.registro import leer_registro
from extractj.revision import SUBCARPETA_ANTES_DESHACER, carpetas_que_faltan, destinos_por_package
from tests.comun import CasoPuente, CasoTemporal, escribir, leer


class Destinos(CasoTemporal):

    def test_carpetas_que_faltan(self):
        os.makedirs(self.ruta("src", "com"))
        self.assertEqual(carpetas_que_faltan(self.ruta("src", "com", "X.java")), [])
        self.assertEqual(carpetas_que_faltan(self.ruta("src", "com", "a", "b", "X.java")),
                         [self.ruta("src", "com", "a"), self.ruta("src", "com", "a", "b")])

    def test_gana_la_raiz_que_tiene_mas_carpetas_del_package(self):
        uno, dos = self.ruta("uno"), self.ruta("dos")
        os.makedirs(os.path.join(uno, "com"))
        os.makedirs(os.path.join(dos, "com", "app"))
        self.assertEqual(destinos_por_package("X.java", "com.app.util", [uno, dos]),
                         [os.path.join(dos, "com", "app", "util", "X.java")])
        # Si empatan, son varios destinos posibles
        self.assertEqual(len(destinos_por_package("X.java", "org.otra", [uno, dos])), 2)


class Forzada(CasoPuente):

    def setUp(self):
        super().setUp()
        self.src = self.ruta("src")
        for nombre in ("A", "B"):
            escribir(self.ruta("src", "p", nombre + ".java"), "package p;\nclass %s {}\n" % nombre)
        self.copia = self.ruta("CopiaJAVA")
        self.respuestas = ["aceptar"]
        self.hacer("extraer", self.formulario((self.src, ".java")))
        self.hacer("cambiar_ajuste", "raiz_nueva", self.src)
        self.dialogos.clear()

    def analizar(self):
        self.puente.entrar_carpetas("devolver", [self.copia])
        return self.hacer("analizar_devolver")

    def vista(self, pestana="todos"):
        return self.puente.ver_revision("devolver", pestana)

    def fila(self, nombre):
        return next(f for f in self.vista()["filas"] if f["fichero"] == nombre)

    def estados(self):
        return {f["fichero"]: f["estado"] for f in self.vista()["filas"]}

    def marcar(self, *nombres):
        for nombre in nombres:
            self.puente.marcar("devolver", self.fila(nombre)["id"], True)

    def nuevo(self, nombre, paquete="p.nuevo"):
        return escribir(os.path.join(self.copia, nombre),
                        "package %s;\nclass %s {}\n" % (paquete, nombre[:-5]))

    def deshacer(self, *respuestas):
        fila = next(f for f in self.puente.ver_historial({})["filas"]
                    if f["tipo"].startswith("Devolución"))
        self.respuestas = list(respuestas)
        return self.hacer("deshacer", fila["id"])

    # -- qué sale en Problemas ---------------------------------------------------
    def test_lo_que_no_esta_en_el_origen_es_un_problema(self):
        self.nuevo("Nuevo.java")                              # .java: va por su package
        escribir(os.path.join(self.copia, "notas.xml"), "<x/>")  # no se sabe adónde va
        os.remove(self.ruta("src", "p", "B.java"))           # estaba registrado
        self.analizar()
        self.assertEqual(self.estados(), {"A.java": "igual", "B.java": "crear",
                                          "Nuevo.java": "crear", "notas.xml": "no_registrado"})
        problemas = {f["fichero"] for f in self.vista("problemas")["filas"]}
        self.assertEqual(problemas, {"B.java", "Nuevo.java", "notas.xml"})
        nuevo = self.fila("Nuevo.java")
        self.assertEqual(nuevo["texto_origen"],
                         "Se creará (falta 1 carpeta): " + self.ruta("src", "p", "nuevo", "Nuevo.java"))
        self.assertEqual((nuevo["marcado"], nuevo["via"], nuevo["elige"]), (False, "Package", "carpeta"))
        self.assertEqual(self.fila("B.java")["texto_origen"],
                         "Se creará: " + self.ruta("src", "p", "B.java"))
        self.assertTrue(all(f["ignorable"] for f in self.vista("problemas")["filas"]))
        # «Marcar cambiados» no los marca: van uno a uno
        self.assertEqual(self.puente.marcar_visibles("devolver", "problemas", True)["marcados"], 0)

    def test_un_java_nuevo_que_si_existe_en_el_origen(self):
        escribir(self.ruta("src", "p", "Suelto.java"), "package p;\nclass Suelto {}\n")
        escribir(os.path.join(self.copia, "Suelto.java"), "package p;\nclass Suelto { int x; }\n")
        self.analizar()
        fila = self.fila("Suelto.java")
        self.assertEqual((fila["estado"], fila["original"]),
                         ("sin_referencia", self.ruta("src", "p", "Suelto.java")))

    # -- crear ------------------------------------------------------------------------
    def test_crear_con_carpetas_pide_permiso_y_se_puede_deshacer(self):
        self.nuevo("Nuevo.java", "p.mas.hondo")
        escribir(os.path.join(self.copia, "A.java"), "package p;\nclass A { int x; }\n")
        self.analizar()
        self.marcar("Nuevo.java")
        destino = self.ruta("src", "p", "mas", "hondo", "Nuevo.java")

        # Cancelar no toca nada
        self.respuestas = ["cancelar"]
        self.assertIsNone(self.hacer("aplicar", "devolver"))
        dialogo = self.dialogos[-1]
        self.assertEqual(dialogo["titulo"], "Crear carpetas y ficheros en el origen")
        self.assertIn(self.ruta("src", "p", "mas", "hondo"), dialogo["texto"])
        self.assertEqual(dialogo["defecto"], "cancelar")
        self.assertEqual([b[0] for b in dialogo["botones"]], ["crear", "resto", "cancelar"])
        self.assertFalse(os.path.exists(self.ruta("src", "p", "mas")))

        # Solo lo demás
        self.respuestas = ["resto", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertIn(b"int x", leer(self.ruta("src", "p", "A.java")))
        self.assertFalse(os.path.exists(self.ruta("src", "p", "mas")))
        self.assertEqual(self.estados()["Nuevo.java"], "crear")

        # Crear
        self.respuestas = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(leer(destino), leer(os.path.join(self.copia, "Nuevo.java")))
        self.assertIn("Se ha creado 1 fichero", self.dialogos[-1]["texto"])
        self.assertIn("Han hecho falta 2 carpetas", self.dialogos[-1]["texto"])
        fila = self.fila("Nuevo.java")
        self.assertEqual((fila["estado"], fila["original"]), ("creado", destino))
        self.assertEqual((fila["tono"], fila["marcado"]), ("hecho", None))
        self.assertEqual(leer_registro(self.copia)[0]["Nuevo.java"], destino)
        self.analizar()
        self.assertEqual(self.estados()["Nuevo.java"], "igual")

        # Deshacer lo borra, con sus carpetas, y el registro queda como antes
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertIn("1 fichero lo creó la devolución", self.dialogos[-2]["texto"])
        self.assertFalse(os.path.exists(self.ruta("src", "p", "mas")))
        self.assertTrue(os.path.isdir(self.ruta("src", "p")))
        self.assertNotIn("Nuevo.java", leer_registro(self.copia)[0])
        self.assertEqual(self.estados()["Nuevo.java"], "crear")
        guardado = self.puente._cfg.historial[1]["copia_seguridad"]
        self.assertEqual(os.listdir(os.path.join(guardado, SUBCARPETA_ANTES_DESHACER)),
                         ["Nuevo.java"])

    def test_lo_creado_se_distingue_de_lo_devuelto(self):
        self.nuevo("Nuevo.java", "p")
        copia = os.path.join(self.copia, "Nuevo.java")
        escribir(os.path.join(self.copia, "A.java"), "package p;\nclass A { int x; }\n")
        self.analizar()
        self.marcar("Nuevo.java")
        self.respuestas = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(self.estados(), {"A.java": "devuelto", "Nuevo.java": "creado",
                                          "B.java": "igual"})
        vista = self.puente.ver_revision("devolver", "hechos")
        self.assertEqual(vista["cuentas"]["hechos"], 2)
        self.assertIn("Devuelto: 1  ·  Creado: 1", vista["texto"])
        # Y en el historial, cuántos
        tipos = [f["tipo"] for f in self.puente.ver_historial({})["filas"]]
        self.assertEqual(tipos[0], "Devolución · 1 creado")

        # Editado y devuelto otra vez, ya estaba en el origen
        escribir(copia, "package p;\nclass Nuevo { int y; }\n")
        self.analizar()
        self.assertEqual(self.estados()["Nuevo.java"], "cambiado")
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(self.estados()["Nuevo.java"], "devuelto")
        self.assertEqual(self.puente.ver_historial({})["filas"][0]["tipo"], "Devolución")
        # Deshacer las dos, de la última a la primera
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertEqual(self.estados()["Nuevo.java"], "cambiado")
        devolucion = next(f["id"] for f in self.puente.ver_historial({})["filas"] if f["deshacer"])
        self.respuestas = ["si", "aceptar"]
        self.assertTrue(self.hacer("deshacer", devolucion))
        self.assertEqual(self.estados()["Nuevo.java"], "crear")

    def test_deshacer_respeta_las_carpetas_que_ya_no_estan_vacias(self):
        self.nuevo("Nuevo.java", "p.otra")
        self.analizar()
        self.marcar("Nuevo.java")
        self.respuestas = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        escribir(self.ruta("src", "p", "otra", "Mio.java"), "de otro")
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertFalse(os.path.exists(self.ruta("src", "p", "otra", "Nuevo.java")))
        self.assertTrue(os.path.isfile(self.ruta("src", "p", "otra", "Mio.java")))

    def test_volver_a_crear_un_original_borrado(self):
        os.remove(self.ruta("src", "p", "B.java"))
        self.analizar()
        self.marcar("B.java")
        self.respuestas = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(leer(self.ruta("src", "p", "B.java")), b"package p;\nclass B {}\n")
        self.assertEqual(self.dialogos[0]["titulo"], "Crear ficheros en el origen")
        # Al deshacer, el registro sigue apuntando ahí: vuelve a salir para crear
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertFalse(os.path.exists(self.ruta("src", "p", "B.java")))
        self.assertIn("B.java", leer_registro(self.copia)[0])
        self.analizar()
        self.assertEqual(self.estados()["B.java"], "crear")

    def test_si_aparece_entre_medias_no_se_pisa(self):
        self.nuevo("Nuevo.java", "p")
        self.analizar()
        self.marcar("Nuevo.java")
        escribir(self.ruta("src", "p", "Nuevo.java"), "otro")
        self.respuestas = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(leer(self.ruta("src", "p", "Nuevo.java")), b"otro")
        self.assertIn("han cambiado desde el análisis", self.dialogos[-1]["texto"])

    def test_elegir_la_carpeta_de_un_fichero_sin_destino(self):
        escribir(os.path.join(self.copia, "notas.xml"), "<x/>")
        self.analizar()
        fila = self.fila("notas.xml")
        self.assertEqual(fila["elige"], "carpeta")
        donde = self.ruta("src", "recursos")
        os.makedirs(donde)
        self.ventana.elegida = donde
        self.assertTrue(self.hacer("elegir_original", "devolver", fila["id"]))
        fila = self.fila("notas.xml")
        self.assertEqual((fila["estado"], fila["via"]), ("crear", "Elegido a mano"))
        self.marcar("notas.xml")
        self.respuestas = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(leer(os.path.join(donde, "notas.xml")), b"<x/>")

    def test_varios_destinos_se_elige_de_la_lista(self):
        otra = self.ruta("otra")
        os.makedirs(otra)
        self.hacer("cambiar_ajuste", "raiz_nueva", otra)
        self.nuevo("Nuevo.java", "q")                        # ninguna raíz tiene «q»
        self.analizar()
        fila = self.fila("Nuevo.java")
        self.assertEqual((fila["estado"], fila["elige"]), ("varios", "lista"))
        elegido = os.path.join(otra, "q", "Nuevo.java")
        self.respuestas = [elegido]
        self.assertTrue(self.hacer("elegir_original", "devolver", fila["id"]))
        self.assertIn("dónde se creará", self.dialogos[-1]["texto"])
        self.assertEqual(self.fila("Nuevo.java")["texto_origen"],
                         "Se creará (falta 1 carpeta): " + elegido)

    # -- la misma carpeta para varios ---------------------------------------------------
    def test_elegir_carpeta_para_varios(self):
        for nombre in ("notas.xml", "datos.xml", "otra.xml"):
            escribir(os.path.join(self.copia, nombre), "<%s/>" % nombre)
        destino = self.ruta("src", "recursos")
        escribir(os.path.join(destino, "datos.xml"), "<viejo/>")
        self.analizar()
        quienes = [self.fila(n)["id"] for n in ("notas.xml", "datos.xml", "A.java")]
        self.assertEqual([self.fila(n)["admite_carpeta"] for n in ("notas.xml", "A.java")],
                         [True, False])
        # Sin elegir, o eligiendo la de las copias, no cambia nada
        self.ventana.elegida = None
        self.assertFalse(self.hacer("elegir_carpeta_para", quienes))
        self.ventana.elegida, self.respuestas = self.copia, ["aceptar"]
        self.assertFalse(self.hacer("elegir_carpeta_para", quienes))
        self.assertEqual(self.estados()["notas.xml"], "no_registrado")

        self.ventana.elegida, self.respuestas = destino, ["aceptar"]
        self.assertTrue(self.hacer("elegir_carpeta_para", quienes))
        self.assertIn("A.java", self.dialogos[-1]["texto"])      # el saltado
        self.assertIn("2 ficheros", self.dialogos[-1]["titulo"])
        self.assertEqual({n: self.estados()[n] for n in ("notas.xml", "datos.xml", "otra.xml")}, {
            "notas.xml": "crear", "datos.xml": "sin_referencia", "otra.xml": "no_registrado"})
        self.assertIn(os.path.join(destino, "notas.xml"), self.fila("notas.xml")["texto_origen"])
        self.assertEqual(self.vista()["marcados"], 0)
        self.assertEqual(os.listdir(destino), ["datos.xml"])     # nada hasta devolver

        # Sin nadie que saltar, no se dice nada; y se puede cambiar de carpeta
        otra = self.ruta("src", "otros")
        self.ventana.elegida = otra
        self.assertTrue(self.hacer("elegir_carpeta_para", [
            self.fila(n)["id"] for n in ("notas.xml", "otra.xml")]))
        for nombre in ("notas.xml", "otra.xml"):
            self.puente.marcar("devolver", self.fila(nombre)["id"], True)
        self.respuestas = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(sorted(os.listdir(otra)), ["notas.xml", "otra.xml"])
        self.assertEqual(leer(os.path.join(destino, "datos.xml")), b"<viejo/>")

    def test_a_la_misma_carpeta_con_el_mismo_nombre_chocan(self):
        otra = self.ruta("CopiaOtra")
        for carpeta in (self.copia, otra):
            escribir(os.path.join(carpeta, "notas.xml"), "<x>%s</x>" % carpeta)
        self.puente.entrar_carpetas("devolver", [self.copia, otra])
        self.hacer("analizar_devolver")
        quienes = [f["id"] for f in self.vista()["filas"] if f["fichero"] == "notas.xml"]
        self.ventana.elegida = self.ruta("src")
        self.assertTrue(self.hacer("elegir_carpeta_para", quienes))
        self.assertEqual([bool(f["choca"]) for f in self.vista()["filas"] if f["id"] in quienes],
                         [True, True])

    def test_si_chocan_en_la_carpeta_elegida_no_sale_ninguna_marcada(self):
        """Dos copias distintas de un original que se ha movido: ya chocaban antes de elegir."""
        self.respuestas = ["aceptar"]
        self.hacer("extraer", self.formulario((self.src, ".java"), nombre_carpeta="otra"))
        for carpeta in (self.copia, self.ruta("otra")):
            escribir(os.path.join(carpeta, "A.java"), "package p;\n// %s\n" % carpeta)
        os.makedirs(self.ruta("src", "q"))
        os.rename(self.ruta("src", "p", "A.java"), self.ruta("src", "q", "A.java"))
        self.puente.entrar_carpetas("devolver", [self.copia, self.ruta("otra")])
        self.hacer("analizar_devolver")

        def suyas():
            return [f for f in self.vista()["filas"] if f["fichero"] == "A.java"]
        self.ventana.elegida = self.ruta("src", "q")
        self.assertTrue(self.hacer("elegir_carpeta_para", [f["id"] for f in suyas()]))
        self.assertEqual([(f["estado"], bool(f["choca"]), f["marcado"]) for f in suyas()],
                         [("cambiado", True, False)] * 2)

    def test_lo_confirmado_no_cambia_aunque_se_este_eligiendo_carpeta(self):
        """Se elige otra carpeta y, mientras se compara, se devuelve: vale lo que se confirma."""
        self.nuevo("Nuevo.java")
        ajeno = escribir(self.ruta("docs", "Nuevo.java"), "nadie ha dicho que se pise")
        self.analizar()
        quien = self.fila("Nuevo.java")["id"]
        self.marcar("Nuevo.java")
        comparando, seguir, elegido = (threading.Event() for _ in range(3))
        de_verdad, recibir = self.puente._con_original, self.puente._destino_eventos

        def lento(*datos):
            comparando.set()
            seguir.wait(10)
            return de_verdad(*datos)

        def aparte(evento):
            if evento["tarea"] != "otra":
                return recibir(evento)
            self.assertEqual((evento["tipo"], evento["resultado"]), ("fin", False))
            elegido.set()

        def confirma(dialogo):
            self.assertIn(self.ruta("src", "p", "nuevo", "Nuevo.java"), dialogo["texto"])
            seguir.set()                     # con la pregunta en pantalla, acaba de comparar
            self.assertTrue(elegido.wait(10))
            return "crear"
        self.ventana.elegida = self.ruta("docs")
        with mock.patch.object(self.puente, "_con_original", lento), \
                mock.patch.object(self.puente, "_destino_eventos", aparte):
            self.puente.elegir_carpeta_para("otra", [quien])
            self.assertTrue(comparando.wait(10))
            self.respuestas = [confirma, "aceptar"]
            self.assertTrue(self.hacer("aplicar", "devolver"))
        self.assertEqual(leer(ajeno), b"nadie ha dicho que se pise")
        self.assertTrue(os.path.isfile(self.ruta("src", "p", "nuevo", "Nuevo.java")))
        # Al acabar se puede volver a elegir
        self.nuevo("Otro.java")
        self.analizar()
        self.assertTrue(self.hacer("elegir_carpeta_para", [self.fila("Otro.java")["id"]]))

    # -- ignorar ----------------------------------------------------------------------
    def test_lo_ignorado_a_lo_que_se_le_elige_carpeta_deja_de_estarlo(self):
        for nombre in ("uno.xml", "dos.xml", "tres.xml"):
            escribir(os.path.join(self.copia, nombre), "<x/>")
        self.analizar()
        ids = {n: self.fila(n)["id"] for n in ("uno.xml", "dos.xml", "tres.xml")}
        self.puente.ignorar("devolver", [ids["uno.xml"], ids["dos.xml"]], True)
        self.ventana.elegida = self.ruta("src")
        self.assertTrue(self.hacer("elegir_carpeta_para", [ids["uno.xml"]]))
        self.assertEqual([e["nombre"] for e in self.leer_config()["ignorados"]], ["dos.xml"])
        self.marcar("uno.xml")
        self.puente.ignorar("devolver", [ids["tres.xml"]], True)     # repasa toda la lista
        self.assertEqual((self.fila("uno.xml")["estado"], self.fila("uno.xml")["marcado"]),
                         ("crear", True))
        self.assertEqual((self.estados()["dos.xml"], self.estados()["tres.xml"]), ("ignorado",) * 2)

    def test_ignorar_varios_y_se_recuerda_en_la_siguiente_extraccion(self):
        for n in range(3):
            self.nuevo("Nuevo%d.java" % n)
        escribir(os.path.join(self.copia, "notas.xml"), "<x/>")
        self.analizar()
        quienes = [f["id"] for f in self.vista("problemas")["filas"]]
        r = self.puente.ignorar("devolver", quienes, True)
        self.assertEqual((r["cambiadas"], r["cuentas"]["problemas"], r["cuentas"]["sin_cambios"]),
                         (4, 0, 6))
        self.assertEqual({f["estado"] for f in self.vista("sin_cambios")["filas"]} - {"igual"},
                         {"ignorado"})
        guardados = self.leer_config()["ignorados"]
        self.assertEqual(len(guardados), 4)
        self.assertIn({"nombre": "notas.xml", "ruta": ""},
                      [{"nombre": e["nombre"], "ruta": e["ruta"]} for e in guardados])

        # Otra extracción: siguen ignorados
        os.rename(self.copia, self.ruta("vieja"))
        self.respuestas = ["aceptar"]
        self.hacer("extraer", self.formulario((self.src, ".java")))
        self.nuevo("Nuevo0.java")
        escribir(os.path.join(self.copia, "notas.xml"), "<y/>")
        self.analizar()
        self.assertEqual(self.estados()["Nuevo0.java"], "ignorado")
        self.assertEqual(self.estados()["notas.xml"], "ignorado")
        self.assertEqual(self.vista()["cuentas"]["problemas"], 0)

        # Dejar de ignorar
        self.puente.ignorar("devolver", [self.fila("Nuevo0.java")["id"]], False)
        self.assertEqual(self.estados()["Nuevo0.java"], "crear")
        self.assertEqual(len(self.puente._cfg.ignorados), 3)

    def test_un_ignorado_en_otro_sitio_no_cuenta(self):
        self.nuevo("Nuevo.java", "p.uno")
        self.analizar()
        self.puente.ignorar("devolver", [self.fila("Nuevo.java")["id"]], True)
        self.nuevo("Nuevo.java", "p.dos")                    # mismo nombre, otro package
        self.analizar()
        self.assertEqual(self.estados()["Nuevo.java"], "crear")

    def test_lo_que_no_es_un_problema_no_se_ignora(self):
        self.analizar()
        self.assertEqual(self.puente.ignorar("devolver", [self.fila("A.java")["id"]], True)["cambiadas"], 0)
        self.assertEqual(self.puente._cfg.ignorados, [])

    def test_quitar_desde_ajustes(self):
        self.nuevo("Nuevo.java")
        self.analizar()
        self.puente.ignorar("devolver", [self.fila("Nuevo.java")["id"]], True)
        ajustes = self.puente.ajustes()
        self.assertEqual([e["nombre"] for e in ajustes["ignorados"]], ["Nuevo.java"])
        self.hacer("cambiar_ajuste", "ignorado_quitado", ajustes["ignorados"][0]["indice"])
        self.assertEqual(self.estados()["Nuevo.java"], "crear")
        self.puente.ignorar("devolver", [self.fila("Nuevo.java")["id"]], True)
        self.hacer("cambiar_ajuste", "ignorados_vaciados", True)
        self.assertEqual((self.puente._cfg.ignorados, self.estados()["Nuevo.java"]), ([], "crear"))
