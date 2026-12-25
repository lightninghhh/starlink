# SPDX-License-Identifier: GPL-3.0-or-later
# Based on OnAir by Kristijonas Adomaitis - https://on-air.dev
# OnAir contributors: https://github.com/adswill/OnAir-SDR/blob/main/CONTRIBUTORS.md
from .create_generator import create_generator

def configure_generator(generator,**changes):
    """Rebuild the source like SyntheticSource regen; validation failure keeps old state."""
    with generator['lock']:
        config=generator['config'].copy()
        unknown=set(changes)-set(config)
        if unknown:raise ValueError('unknown generator settings: '+', '.join(sorted(unknown)))
        config.update(changes)
        replacement=create_generator(**config)
        lock=generator['lock'];generator.clear();generator.update(replacement);generator['lock']=lock
