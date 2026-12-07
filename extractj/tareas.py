"""Cancelar un trabajo largo: el hilo mira un aviso cada poco y lo deja."""



class AnalisisCancelado(Exception):
    """El usuario ha salido de la pantalla: el hilo deja lo que este haciendo."""


def comprobar_cancelado(cancelar):
    """'cancelar' es una funcion sin argumentos (Event.is_set) o None."""
    if cancelar is not None and cancelar():
        raise AnalisisCancelado()
