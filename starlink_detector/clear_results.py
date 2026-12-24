# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
def clear_results(mode):
    """Queue clear; preserve upstream separate flags and short-circuit order."""
    with mode['lock']:mode['clear_pending']=True
