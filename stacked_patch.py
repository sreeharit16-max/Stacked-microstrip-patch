"""
Upper (parasitic) patch dimensions for a stacked microstrip patch antenna
Uses only the Python 'math' module.

Layer order (bottom to top):
    ground plane
    lower substrate (h_low, er_low)
    lower patch (driven, inset-fed)
    air gap h_g            <- fixed by the user
    upper substrate h_s    <- carries the upper patch
    upper patch (parasitic)

Two upper-board orientations are supported:
    "top"  : upper patch printed on top of the upper substrate (patch faces up)
             -> field between patches passes through air gap + upper substrate
    "down" : upper board flipped, patch faces down into the air gap
             -> field between patches passes through air only

Method: transmission-line model with the layered region between the two
patches replaced by an equivalent permittivity (series-capacitor model).
The lower patch is treated as the upper patch's ground. The result is a
starting value for CST: sweep Lu (about +/-10 %) to fine-tune.
"""

import math

C0 = 299_792_458.0      # speed of light (m/s)


# --------------------------------------------------------------------------
# Equations
# --------------------------------------------------------------------------
def equivalent_permittivity(h_g, h_s, er_g, er_s, orientation):
    """Equivalent permittivity and height of the region between the patches."""
    if orientation == "down":
        return er_g, h_g                       # only the air (or foam) gap
    h_total = h_g + h_s
    er_eq = h_total / (h_g / er_g + h_s / er_s)  # layers in series
    return er_eq, h_total


def patch_width(f0, er):
    return C0 / (2 * f0) * math.sqrt(2 / (er + 1))


def effective_permittivity(er, h, w):
    return (er + 1) / 2 + (er - 1) / 2 * (1 + 12 * h / w) ** -0.5


def fringing_extension(eeff, h, w):
    return 0.412 * h * (eeff + 0.3) * (w / h + 0.264) / ((eeff - 0.258) * (w / h + 0.8))


def patch_length(f0, eeff, dl):
    return C0 / (2 * f0 * math.sqrt(eeff)) - 2 * dl


def design_upper_patch(f0, h_g, h_s, er_s, er_g=1.0, orientation="top", w_fixed=None):
    """Return a dict with the upper-patch design (lengths in metres)."""
    er_eq, h_eq = equivalent_permittivity(h_g, h_s, er_g, er_s, orientation)
    w = w_fixed if w_fixed else patch_width(f0, er_eq)
    eeff = effective_permittivity(er_eq, h_eq, w)
    dl = fringing_extension(eeff, h_eq, w)
    length = patch_length(f0, eeff, dl)
    return {"er_eq": er_eq, "h_eq": h_eq, "W": w, "eeff": eeff, "dL": dl, "L": length}


# --------------------------------------------------------------------------
# User input
# --------------------------------------------------------------------------
def ask(prompt, default, minimum=0.0):
    while True:
        text = input(f"{prompt} [{default}]: ").strip().replace(",", ".")
        if text == "":
            return default
        try:
            value = float(text)
            if value > minimum:
                return value
            print(f"  Please enter a value greater than {minimum}.")
        except ValueError:
            print("  Please enter a number.")


def ask_choice(prompt, options, default):
    while True:
        text = input(f"{prompt} {options} [{default}]: ").strip().lower()
        if text == "":
            return default
        if text in options:
            return text
        print(f"  Please enter one of {options}.")


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
if __name__ == "__main__":
    # ---- Fixed design values (edit here if needed) -----------------------
    ER_S = 2.0              # upper substrate relative permittivity
    ER_GAP = 1.0            # air gap permittivity (1.0 = air, ~1.07 = foam)
    LOWER_W_MM = 21.102     # lower patch width (mm); upper width is kept equal.
                            # Set to None to calculate the width from the equations.

    print("Upper patch design for a stacked microstrip antenna\n")

    # ---- User inputs ------------------------------------------------------
    h_g = ask("Air gap h_g (mm)", 3.0) * 1e-3
    h_s = ask("Upper substrate height h_s (mm)", 1.535) * 1e-3
    f0 = ask("Resonant frequency (GHz)", 5.8) * 1e9
    orientation = ask_choice("Upper patch position: on 'top' of the substrate "
                             "or facing 'down' into the air gap?", ("top", "down"), "top")

    w_fixed = LOWER_W_MM * 1e-3 if LOWER_W_MM else None
    d = design_upper_patch(f0, h_g, h_s, ER_S, ER_GAP, orientation, w_fixed)

    print("\n--- Results ---")
    if orientation == "top":
        print(f"Region between patches : air gap {h_g*1e3:.3f} mm + substrate {h_s*1e3:.3f} mm")
    else:
        print(f"Region between patches : air gap {h_g*1e3:.3f} mm only")
    print(f"Equivalent er          : {d['er_eq']:.3f}")
    print(f"Height used            : {d['h_eq']*1e3:.3f} mm")
    print(f"Effective permittivity : {d['eeff']:.3f}")
    print(f"Fringing extension dL  : {d['dL']*1e3:.3f} mm")
    print(f"Upper patch width  Wu  : {d['W']*1e3:.3f} mm")
    print(f"Upper patch length Lu  : {d['L']*1e3:.3f} mm")
    print(f"Suggested CST sweep Lu : {0.9*d['L']*1e3:.2f} to {1.1*d['L']*1e3:.2f} mm")

    # Ready-to-paste CST parameter values
    print("\nCST parameters:")
    print(f"  hg = {h_g*1e3:.3f}")
    print(f"  h2s = {h_s*1e3:.3f}")
    print(f"  Wu = {d['W']*1e3:.3f}")
    print(f"  Lu = {d['L']*1e3:.3f}")