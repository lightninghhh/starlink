# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
def reset_receiver(mode):
    """Queue reset; a subsequent valid feed, even empty, consumes the request."""
    with mode['lock']:mode['reset_pending']=True
