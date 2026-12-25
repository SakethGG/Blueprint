"""The assembly with a plug in each socket: `cad model interference` on it must find nothing (MECH-10).

Blueprint's own fit check places plugs for bought modules only, so this one covers the custom board.
"""
import build123d as bd
from cad import model

import vendor as V
from assembly import assembly


@model
def plug_check():
    return bd.Compound(children=[assembly().shape, *V.plugs()], label="plug_check")


if __name__ == "__main__":
    plug_check()
