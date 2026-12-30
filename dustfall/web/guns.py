"""The guns, and the hands that hold them.

Side views use (forward, up) in metres, measured from the top of the grip.
"""

from math import pi, sin

from ..reloading import cues, load_shells, swap_magazine
from .builder import Builder
from .interop import document, js, three

STEEL = "#4a4e54"
BLACK = "#26282b"
POLYMER = "#1d1f21"
TAN = "#8a7355"
GLOVE = "#2d2b28"
PALM = "#4b4438"
SLEEVE = "#7c7458"
VOID = "#030303"

MUZZLE = {"pistol": (0.14, 0.034), "rifle": (0.575, 0.05), "shotgun": (0.6, 0.047),
          "m16a4": (0.66, 0.05), "p90": (0.27, 0.036), "ak47": (0.585, 0.05), "scarl": (0.585, 0.05)}


def _trigger(b, guard_front=0.066):
    f = guard_front
    b.profile("matte", POLYMER, [(0.0, 0.004), (f, 0.004), (f - 0.004, -0.03), (0.008, -0.034)],
              0.012, bevel=0.0015,
              hole=[(0.004, 0.0), (0.012, -0.029), (f - 0.008, -0.026), (f - 0.005, 0.0)])
    b.profile("hard", BLACK, [(0.026, 0.004), (0.034, 0.004), (0.036, -0.02), (0.029, -0.018)],
              0.006, bevel=0.001)


def pistol(b, action, clip):
    # Black frame, with a rail under the muzzle
    b.profile("matte", POLYMER, [(-0.066, 0.022), (-0.06, 0.008), (-0.045, 0.002), (0.07, 0.002), (0.076, 0.008), (0.122, 0.008), (0.124, 0.022)], 0.027)
    for i in range(3):
        b.box("matte", VOID, (0.0276, 0.003, 0.005), (0, 0.0095, -0.09 - i * 0.011))
    # Grip: rounded back, checkered sides with a plain disc
    b.profile("matte", POLYMER, [(-0.052, 0.008), (0.006, 0.008), (0.002, -0.02), (-0.012, -0.06), (-0.02, -0.101),
                                 (-0.074, -0.101), (-0.076, -0.09), (-0.061, -0.05), (-0.052, -0.015)], 0.031, bevel=0.007)
    b.profile("matte", "#34373a", [(-0.05, -0.02), (-0.006, -0.02), (-0.017, -0.06), (-0.025, -0.096), (-0.066, -0.096), (-0.056, -0.055)], 0.0325, bevel=0.001)
    for i in range(12):
        y = -0.024 - i * 0.0061
        b.box("matte", "#141516", (0.0331, 0.0014, 0.038), (0, y, 0.0275 - (y + 0.02) * 0.24))
    for i in range(6):
        b.box("matte", "#141516", (0.0331, 0.07, 0.0014), (0, -0.058, 0.0195 + i * 0.0066), (0.24, 0, 0))
    for side in (-1, 1):
        b.limb("matte", POLYMER, (side * 0.0155, -0.032, 0.033), (side * 0.0172, -0.032, 0.033), 0.007, 0.007, 14, joints=False)
    b.box("glow", VOID, (0.02, 0.002, 0.036), (0, -0.1015, 0.047))  # The empty magazine well
    clip.rounded("matte", BLACK, (0.031, 0.008, 0.06), (0, -0.105, 0.046), bevel=0.003)
    clip.profile("hard", "#8d9195", [(-0.027, 0.0), (0.0, 0.0), (-0.03, -0.102), (-0.065, -0.102)], 0.019, bevel=0.002)
    clip.limb("hard", "#c9963f", (0, 0.003, 0.018), (0, 0.003, 0.0), 0.005, 0.0035, 10)
    _trigger(b)
    # Controls on the frame
    b.rounded("hard", "#a9adb1", (0.0286, 0.005, 0.028), (0, 0.0145, 0.02), bevel=0.001)
    b.rounded("matte", BLACK, (0.031, 0.006, 0.014), (0, 0.0215, 0.046), bevel=0.0015)
    b.ball("matte", BLACK, (0.0165, 0.0035, 0.0035), (0, -0.012, 0.0), detail=8)
    b.barrel("hard", "#8b8f94", 0.0075, 0.1, 0.132, 0.036)
    b.barrel("glow", VOID, 0.0052, 0.12, 0.1325, 0.036)

    # Brushed steel slide, sloping down behind the rear sight
    silver = "#b4b7ba"
    action.profile("hard", silver, [(-0.068, 0.022), (0.126, 0.022), (0.128, 0.03), (0.125, 0.047), (0.121, 0.05),
                                    (-0.052, 0.05), (-0.066, 0.036)], 0.027, bevel=0.0035)
    action.box("hard", "#7d8185", (0.0274, 0.0012, 0.12), (0, 0.0345, -0.062))
    for i in range(9):
        action.box("hard", "#5d6165", (0.0276, 0.014, 0.0018), (0, 0.0305, 0.047 - i * 0.0048))
    action.box("hard", "#5a5e62", (0.0278, 0.0135, 0.036), (0.0003, 0.0435, -0.03))
    action.box("hard", "#44474a", (0.0279, 0.004, 0.05), (0, 0.0412, 0.018))
    action.profile("matte", VOID, [(-0.056, 0.0495), (-0.028, 0.0495), (-0.034, 0.053), (-0.05, 0.053)], 0.022, bevel=0.001)
    action.box("matte", VOID, (0.006, 0.008, 0.007), (-0.0085, 0.054, 0.05))
    action.box("matte", VOID, (0.006, 0.008, 0.007), (0.0085, 0.054, 0.05))
    action.box("matte", VOID, (0.004, 0.008, 0.008), (0, 0.054, -0.114))
    action.box("glow", "#d8ffd0", (0.0025, 0.0025, 0.001), (0, 0.0555, -0.1095))


def rifle(b, action, clip):
    # Receivers, magazine well and magazine
    b.profile("hard", BLACK, [(-0.075, 0.03), (0.13, 0.03), (0.13, 0.07), (-0.06, 0.07), (-0.075, 0.06)], 0.036)
    b.profile("hard", BLACK, [(-0.075, 0.0), (0.05, -0.002), (0.052, -0.035), (0.118, -0.035),
                              (0.122, 0.03), (-0.075, 0.03)], 0.031)
    # Magazine
    clip.profile("matte", TAN, [(0.057, -0.02), (0.112, -0.02), (0.116, -0.07), (0.126, -0.115),
                             (0.142, -0.155), (0.09, -0.172), (0.072, -0.12), (0.061, -0.07)], 0.024)
    for i in range(4):
        clip.box("matte", "#6d5a41", (0.0255, 0.004, 0.044), (0, -0.075 - i * 0.02, -0.092 - i * 0.0055), (-0.18, 0, 0))
    b.profile("matte", POLYMER, [(-0.05, 0.004), (0.0, 0.004), (-0.012, -0.05), (-0.022, -0.098),
                                 (-0.068, -0.09), (-0.052, -0.04)], 0.028, bevel=0.006)
    _trigger(b, 0.056)
    b.box("glow", VOID, (0.018, 0.002, 0.046), (0, -0.0355, -0.085))  # The empty magazine well
    b.box("matte", VOID, (0.002, 0.016, 0.055), (0.0178, 0.052, -0.045))
    b.barrel("hard", STEEL, 0.007, -0.085, -0.055, 0.046, 0.017, 8)
    b.rounded("hard", STEEL, (0.004, 0.006, 0.02), (-0.018, 0.018, 0.02), bevel=0.001)
    for u, y in ((-0.055, 0.012), (0.03, 0.012), (0.11, 0.02)):
        b.ball("hard", STEEL, (0.0172, 0.004, 0.004), (0, y, -u), detail=8)

    # Handguard, rail and barrel
    b.barrel("matte", TAN, 0.029, 0.13, 0.4, 0.047, sides=8)
    for i in range(5):
        for side in (-1, 1):
            b.rounded("matte", VOID, (0.004, 0.011, 0.034), (side * 0.0262, 0.047, -0.165 - i * 0.049), bevel=0.0015)
    b.box("hard", BLACK, (0.017, 0.008, 0.46), (0, 0.075, -0.165))
    for i in range(38):
        b.box("hard", "#303337", (0.021, 0.005, 0.0065), (0, 0.081, 0.058 - i * 0.012))
    b.barrel("hard", BLACK, 0.0085, 0.4, 0.53, 0.05)
    b.rounded("hard", BLACK, (0.02, 0.03, 0.022), (0, 0.055, -0.43), bevel=0.003)
    b.barrel("hard", STEEL, 0.0125, 0.525, 0.575, 0.05)
    for i in range(3):
        b.box("matte", VOID, (0.0256, 0.007, 0.006), (0, 0.05, -0.537 - i * 0.012))
    b.barrel("glow", VOID, 0.006, 0.56, 0.5755, 0.05)

    # Stock
    b.barrel("hard", BLACK, 0.0145, -0.24, -0.07, 0.045)
    b.profile("matte", POLYMER, [(-0.12, 0.066), (-0.29, 0.07), (-0.298, 0.06), (-0.298, -0.062),
                                 (-0.28, -0.066), (-0.262, -0.05), (-0.19, 0.012), (-0.12, 0.022)],
              0.036, bevel=0.006)
    b.rounded("matte", "#101112", (0.034, 0.135, 0.014), (0, 0.002, 0.303), bevel=0.004)

    # Red dot sight
    b.rounded("hard", BLACK, (0.026, 0.02, 0.05), (0, 0.092, -0.03), bevel=0.003)
    b.tube("hard", BLACK, 0.0185, 0.0158, 0.06, (0, 0.119, -0.03))
    b.barrel("hard", STEEL, 0.007, 0.02, 0.036, 0.119, 0.02, 10)
    b.ball("glow", "#ff2010", (0.0007, 0.0007, 0.0007), (0, 0.119, -0.03), detail=8)

    action.box("hard", "#a3a7ab", (0.0015, 0.013, 0.05), (0.0182, 0.053, -0.044))
    action.rounded("hard", STEEL, (0.05, 0.006, 0.012), (0, 0.066, 0.078), bevel=0.002)


def shotgun(b, action, clip):
    # Semi-automatic: slim receiver, bolt on the right
    b.profile("hard", BLACK, [(-0.06, 0.01), (-0.035, 0.0), (0.13, 0.0), (0.135, 0.012), (0.135, 0.062), (0.0, 0.063), (-0.035, 0.057), (-0.06, 0.045)],
              0.036, bevel=0.006)
    b.box("matte", VOID, (0.002, 0.016, 0.075), (0.0176, 0.044, -0.085))
    b.box("matte", VOID, (0.002, 0.005, 0.05), (0.0178, 0.036, -0.02))
    b.rounded("hard", "#8d9195", (0.003, 0.008, 0.02), (0.0183, 0.02, -0.108), bevel=0.001)
    for u, y in ((-0.02, 0.014), (0.06, 0.012)):
        b.ball("hard", STEEL, (0.0186, 0.003, 0.003), (0, y, -u), detail=8)
    b.box("matte", VOID, (0.022, 0.004, 0.06), (0, -0.0005, -0.1))  # Loading gate
    _trigger(b)

    # Rail and ring sight
    b.box("hard", BLACK, (0.016, 0.007, 0.1), (0, 0.066, -0.068))
    for i in range(8):
        b.box("hard", "#303337", (0.02, 0.005, 0.0065), (0, 0.071, -0.024 - i * 0.0125))
    b.rounded("hard", BLACK, (0.026, 0.012, 0.03), (0, 0.068, 0.0), bevel=0.003)
    for side in (-1, 1):
        b.profile("hard", BLACK, [(-0.012, 0.07), (0.014, 0.07), (0.006, 0.091), (-0.008, 0.091)], 0.003, (side * 0.0135, 0, 0), bevel=0.0008)
    b.tube("hard", BLACK, 0.0112, 0.0082, 0.005, (0, 0.088, 0.002))

    # Barrel over a magazine tube almost as long
    b.barrel("hard", "#303336", 0.0118, 0.13, 0.6, 0.047)
    b.barrel("glow", VOID, 0.0094, 0.58, 0.6005, 0.047)
    b.barrel("hard", BLACK, 0.0138, 0.4, 0.615, 0.017)
    b.barrel("hard", "#303336", 0.0148, 0.59, 0.618, 0.017)
    b.rounded("hard", BLACK, (0.031, 0.056, 0.02), (0, 0.032, -0.515), bevel=0.005)
    for side in (-1, 1):  # Sling loop on the clamp
        b.limb("hard", STEEL, (side * 0.014, 0.026, -0.515), (side * 0.021, 0.026, -0.515), 0.0065, 0.0065, 12, joints=False)
    b.rounded("hard", BLACK, (0.018, 0.012, 0.03), (0, 0.061, -0.572), bevel=0.002)
    _iron_front(b, 0.572, 0.066, 0.088)

    # Long smooth fore-end with a finger groove
    b.profile("matte", POLYMER, [(0.132, 0.0), (0.16, -0.006), (0.39, -0.004), (0.415, 0.006), (0.415, 0.03), (0.4, 0.043), (0.132, 0.05)], 0.043, bevel=0.012)
    b.rounded("matte", "#111213", (0.0436, 0.01, 0.2), (0, 0.024, -0.275), bevel=0.003)
    for i in range(6):
        b.box("matte", BLACK, (0.02, 0.005, 0.006), (0, -0.006, -0.33 - i * 0.012))

    # Stock with a full, curved grip
    b.profile("matte", POLYMER, [(-0.045, 0.05), (-0.04, 0.002), (-0.062, -0.03), (-0.088, -0.062), (-0.122, -0.066), (-0.136, -0.045),
                                 (-0.165, -0.03), (-0.355, -0.09), (-0.365, -0.082), (-0.37, 0.026), (-0.36, 0.034), (-0.16, 0.026), (-0.09, 0.04)], 0.038, bevel=0.009)
    b.profile("matte", "#2d3033", [(-0.066, 0.005), (-0.078, -0.028), (-0.098, -0.052), (-0.118, -0.054), (-0.126, -0.035), (-0.112, 0.0)], 0.0388, bevel=0.001)
    b.rounded("matte", "#101112", (0.037, 0.124, 0.02), (0, -0.028, 0.376), bevel=0.005)
    b.limb("hard", STEEL, (-0.006, -0.073, 0.3), (0.006, -0.073, 0.3), 0.004, 0.004, 8)

    action.box("hard", "#8d9195", (0.0024, 0.011, 0.06), (0.018, 0.044, -0.085))
    # One shell, seen only while loading
    clip.limb("matte", "#a32a1c", (0, 0, -0.03), (0, 0, 0.018), 0.0098, 0.0098, 12, joints=False)
    clip.limb("hard", "#d9a94a", (0, 0, 0.018), (0, 0, 0.03), 0.0103, 0.0103, 12, joints=False)

    action.limb("hard", BLACK, (0.016, 0.042, -0.095), (0.04, 0.042, -0.095), 0.005, 0.0065, 10)


def _iron_front(b, u, base, top):
    """A post between two ears. Its tip is the point of aim."""
    b.box("hard", BLACK, (0.0026, top - base, 0.004), (0, (top + base) / 2, -u))
    for side in (-1, 1):
        b.box("hard", BLACK, (0.003, top - base + 0.006, 0.012), (side * 0.0125, (top + base) / 2 + 0.003, -u))
    b.box("hard", BLACK, (0.03, 0.008, 0.02), (0, base, -u))


def m16a4(b, action, clip):
    # Receivers, with the carrying handle on top
    b.profile("hard", BLACK, [(-0.075, 0.03), (0.13, 0.03), (0.13, 0.072), (-0.06, 0.072), (-0.075, 0.06)], 0.036)
    b.profile("hard", BLACK, [(-0.075, 0.0), (0.05, -0.002), (0.052, -0.035), (0.118, -0.035),
                              (0.122, 0.03), (-0.075, 0.03)], 0.031)
    b.profile("hard", "#1f2123", [(-0.065, 0.07), (0.115, 0.07), (0.1, 0.113), (0.085, 0.12), (-0.058, 0.12), (-0.068, 0.112)],
              0.017, hole=[(-0.032, 0.08), (0.092, 0.08), (0.08, 0.106), (-0.032, 0.106)])
    b.rounded("hard", BLACK, (0.03, 0.012, 0.034), (0, 0.12, 0.042), bevel=0.002)
    b.tube("hard", BLACK, 0.0125, 0.0085, 0.006, (0, 0.139, 0.042))
    b.barrel("hard", STEEL, 0.0045, -0.048, -0.036, 0.119, 0.017, 10)
    # Straight magazine with a slight curve at the foot
    clip.profile("hard", "#3b3e41", [(0.057, -0.02), (0.112, -0.02), (0.115, -0.09), (0.127, -0.15), (0.075, -0.162), (0.061, -0.09)], 0.022)
    for u in (0.073, 0.09):
        clip.box("hard", "#2b2d30", (0.0235, 0.09, 0.004), (0, -0.075, -u - 0.003))
    b.profile("matte", POLYMER, [(-0.05, 0.004), (0.0, 0.004), (-0.012, -0.05), (-0.022, -0.098),
                                 (-0.068, -0.09), (-0.052, -0.04)], 0.028, bevel=0.006)
    _trigger(b, 0.056)
    b.box("glow", VOID, (0.018, 0.002, 0.046), (0, -0.0355, -0.085))  # The empty magazine well
    b.box("matte", VOID, (0.002, 0.016, 0.055), (0.0178, 0.052, -0.045))
    b.barrel("hard", STEEL, 0.007, -0.085, -0.055, 0.046, 0.017, 8)

    # Long railed handguard, thin barrel, front sight tower
    b.barrel("matte", "#232527", 0.028, 0.13, 0.42, 0.05, sides=12)
    for i in range(20):
        u = 0.15 + i * 0.0135
        b.box("hard", "#303337", (0.016, 0.004, 0.0065), (0, 0.0795, -u))
        for side in (-1, 1):
            b.box("hard", "#303337", (0.004, 0.016, 0.0065), (side * 0.0288, 0.05, -u))
    b.barrel("hard", BLACK, 0.008, 0.42, 0.62, 0.05)
    b.profile("hard", BLACK, [(0.425, 0.04), (0.475, 0.04), (0.462, 0.115), (0.446, 0.115)], 0.014, bevel=0.002)
    _iron_front(b, 0.454, 0.115, 0.139)
    b.barrel("hard", STEEL, 0.0115, 0.615, 0.66, 0.05)
    for i in range(3):
        b.box("matte", VOID, (0.0236, 0.005, 0.005), (0, 0.05, -0.625 - i * 0.01))
    b.barrel("glow", VOID, 0.006, 0.64, 0.6605, 0.05)

    # Solid stock
    b.profile("matte", POLYMER, [(-0.075, 0.066), (-0.31, 0.068), (-0.318, 0.06), (-0.318, -0.07),
                                 (-0.305, -0.072), (-0.13, 0.006), (-0.075, 0.012)], 0.036, bevel=0.006)
    b.rounded("matte", "#101112", (0.034, 0.138, 0.01), (0, -0.002, 0.321), bevel=0.003)

    action.box("hard", "#a3a7ab", (0.0015, 0.013, 0.05), (0.0182, 0.053, -0.044))
    action.rounded("hard", STEEL, (0.05, 0.006, 0.012), (0, 0.064, 0.082), bevel=0.002)


def p90(b, action, clip):
    # One smooth shell: the stock is behind the grip, joined to it above and below
    shell = "#222427"
    b.profile("matte", shell, [(0.17, 0.012), (0.17, 0.05), (0.15, 0.062), (-0.27, 0.062), (-0.282, 0.05), (-0.282, 0.0), (-0.1, -0.002), (0.0, 0.002)], 0.046, bevel=0.007)
    b.profile("matte", shell, [(-0.12, 0.01), (-0.102, -0.04), (-0.112, -0.1), (-0.27, -0.104), (-0.282, -0.092), (-0.282, 0.01)], 0.046, bevel=0.007)
    b.profile("matte", shell, [(-0.05, 0.008), (0.0, 0.008), (-0.01, -0.05), (-0.014, -0.1), (-0.066, -0.1), (-0.054, -0.045)], 0.031, bevel=0.007)
    b.profile("matte", shell, [(0.0, -0.082), (0.0, -0.102), (-0.14, -0.106), (-0.14, -0.084)], 0.03, bevel=0.005)
    # The loop that the left hand holds
    b.profile("matte", shell, [(-0.012, 0.012), (0.17, 0.012), (0.168, -0.03), (0.135, -0.082), (0.1, -0.088), (0.082, -0.052), (0.03, -0.04), (-0.008, -0.04)],
              0.03, bevel=0.005, hole=[(0.004, 0.003), (0.142, 0.003), (0.14, -0.022), (0.122, -0.064), (0.108, -0.064), (0.094, -0.036), (0.034, -0.029), (0.004, -0.029)])
    b.profile("hard", BLACK, [(0.026, 0.004), (0.034, 0.004), (0.036, -0.02), (0.029, -0.018)], 0.006, bevel=0.001)
    b.rounded("matte", "#101112", (0.044, 0.155, 0.012), (0, -0.021, 0.286), bevel=0.004)
    for u, y in ((-0.25, 0.03), (-0.25, -0.08), (-0.15, -0.08), (0.12, 0.035)):
        b.ball("hard", STEEL, (0.0238, 0.004, 0.004), (0, y, -u), detail=8)
    b.box("matte", VOID, (0.0475, 0.014, 0.05), (0, 0.035, 0.02))

    # Smoky magazine lying along the top, showing its brass
    clip.rounded("hard", "#4a4234", (0.034, 0.022, 0.3), (0, 0.073, 0.115), bevel=0.005)
    for i in range(24):
        clip.box("hard", "#b98b3e", (0.0352, 0.009, 0.005), (0, 0.073, 0.245 - i * 0.0115))
    clip.rounded("matte", BLACK, (0.037, 0.025, 0.02), (0, 0.073, 0.262), bevel=0.003)

    b.box("glow", VOID, (0.026, 0.002, 0.27), (0, 0.0625, 0.11))  # Where it lies

    # Barrel, rails and sight
    b.barrel("hard", STEEL, 0.0095, 0.165, 0.27, 0.036)
    for i in range(4):
        b.barrel("hard", BLACK, 0.0125, 0.215 + i * 0.013, 0.223 + i * 0.013, 0.036)
    b.barrel("glow", VOID, 0.0055, 0.25, 0.2705, 0.036)
    b.box("hard", BLACK, (0.02, 0.032, 0.11), (0, 0.078, -0.09))
    for side in (-1, 1):
        b.box("hard", "#303337", (0.006, 0.01, 0.1), (side * 0.0255, 0.045, -0.105))
    for i in range(8):
        b.box("hard", "#303337", (0.024, 0.005, 0.0065), (0, 0.096, -0.043 - i * 0.0128))
    b.rounded("hard", BLACK, (0.026, 0.014, 0.06), (0, 0.102, -0.088), bevel=0.003)
    b.tube("hard", BLACK, 0.0195, 0.0165, 0.07, (0, 0.126, -0.088))
    b.ball("glow", "#ff2010", (0.0008, 0.0008, 0.0008), (0, 0.126, -0.088), detail=8)

    action.box("hard", STEEL, (0.056, 0.01, 0.014), (0, 0.05, -0.075))


def ak47(b, action, clip):
    # Stamped receiver with a rounded cover
    b.profile("hard", BLACK, [(-0.085, 0.0), (0.135, -0.004), (0.135, 0.052), (-0.085, 0.052)], 0.034)
    b.barrel("hard", "#303336", 0.0165, -0.085, 0.1, 0.053, sides=16)
    for i in range(5):
        b.barrel("hard", "#1e2022", 0.0172, -0.05 + i * 0.026, -0.045 + i * 0.026, 0.053, sides=16)
    for u, y in ((-0.06, 0.012), (0.02, 0.03), (0.12, 0.012)):
        b.ball("hard", STEEL, (0.0185, 0.0035, 0.0035), (0, y, -u), detail=8)
    b.box("hard", STEEL, (0.003, 0.009, 0.085), (0.0185, 0.03, -0.02), (0.12, 0, 0))  # Safety lever
    b.profile("matte", POLYMER, [(-0.05, 0.004), (0.0, 0.004), (-0.016, -0.05), (-0.03, -0.098),
                                 (-0.07, -0.09), (-0.052, -0.04)], 0.028, bevel=0.006)
    _trigger(b, 0.058)
    b.box("glow", VOID, (0.018, 0.002, 0.044), (0, -0.0045, -0.091))  # The empty magazine well
    # The long curved magazine
    outer = [(0.063, 0.0), (0.068, -0.05), (0.08, -0.1), (0.1, -0.148), (0.13, -0.19)]
    inner = [(0.172, -0.158), (0.146, -0.12), (0.129, -0.08), (0.12, -0.04), (0.117, 0.0)]
    clip.profile("hard", "#2e3134", outer + inner, 0.025)
    for t in (0.3, 0.55, 0.8):  # Pressed ribs that follow the curve
        rib = [(f + (g - f) * t, y + (h - y) * t) for (f, y), (g, h) in zip(outer, reversed(inner))]
        for (f, y), (g, h) in zip(rib[1:], rib[2:]):
            for side in (-1, 1):
                clip.limb("hard", "#1f2123", (side * 0.0125, y, -f), (side * 0.0125, h, -g), 0.0022, 0.0022, 6, joints=False)

    # Handguards, gas tube and barrel
    b.rounded("matte", POLYMER, (0.043, 0.04, 0.17), (0, 0.036, -0.225), bevel=0.008)
    b.rounded("matte", POLYMER, (0.032, 0.024, 0.14), (0, 0.072, -0.23), bevel=0.007)
    for i in range(6):
        b.box("matte", "#101112", (0.0445, 0.022, 0.006), (0, 0.036, -0.165 - i * 0.024))
    b.barrel("hard", BLACK, 0.0085, 0.29, 0.56, 0.05)
    b.barrel("hard", STEEL, 0.0085, 0.3, 0.385, 0.073)
    b.profile("hard", BLACK, [(0.37, 0.04), (0.395, 0.04), (0.395, 0.066), (0.378, 0.084), (0.366, 0.082)], 0.018, bevel=0.002)
    b.barrel("hard", STEEL, 0.003, 0.3, 0.53, 0.031, sides=6)
    b.profile("hard", BLACK, [(0.495, 0.038), (0.525, 0.038), (0.518, 0.078), (0.502, 0.078)], 0.014, bevel=0.002)
    _iron_front(b, 0.51, 0.078, 0.097)
    b.barrel("hard", STEEL, 0.0125, 0.55, 0.585, 0.05)
    b.barrel("glow", VOID, 0.0065, 0.565, 0.5855, 0.05)
    # Notch on the rear sight block
    b.rounded("hard", BLACK, (0.028, 0.03, 0.05), (0, 0.07, -0.128), bevel=0.003)
    b.box("hard", STEEL, (0.014, 0.004, 0.055), (0, 0.087, -0.12), (0.06, 0, 0))
    for side in (-1, 1):
        b.box("matte", VOID, (0.006, 0.01, 0.004), (side * 0.0065, 0.0925, -0.098))

    # Sliding stock
    b.barrel("hard", BLACK, 0.0135, -0.23, -0.08, 0.036)
    b.profile("matte", POLYMER, [(-0.13, 0.055), (-0.285, 0.058), (-0.295, 0.048), (-0.295, -0.07),
                                 (-0.275, -0.074), (-0.255, -0.05), (-0.2, 0.0), (-0.13, 0.016)], 0.034, bevel=0.006)
    b.rounded("matte", "#101112", (0.033, 0.13, 0.012), (0, -0.008, 0.3), bevel=0.004)

    action.box("hard", "#a3a7ab", (0.0015, 0.012, 0.06), (0.0166, 0.055, -0.05))
    action.barrel("hard", STEEL, 0.0045, 0.068, 0.078, 0.055, 0.026, 8)
    action.limb("hard", STEEL, (0.014, 0.055, -0.073), (0.04, 0.058, -0.073), 0.0045, 0.0055, 8)


def scarl(b, action, clip):
    # Tall, square upper receiver that runs on over the barrel
    b.profile("hard", "#2b2d30", [(-0.09, 0.028), (0.34, 0.028), (0.35, 0.036), (0.35, 0.074), (-0.09, 0.074)], 0.039, bevel=0.004)
    b.profile("matte", POLYMER, [(-0.09, 0.0), (0.05, -0.002), (0.052, -0.038), (0.122, -0.038), (0.128, 0.03), (-0.09, 0.03)], 0.034)
    b.box("hard", BLACK, (0.017, 0.007, 0.43), (0, 0.077, -0.13))
    for i in range(35):
        b.box("hard", "#303337", (0.021, 0.005, 0.0065), (0, 0.082, 0.077 - i * 0.0122))
    for i in range(10):  # Rails on both sides and underneath
        for side in (-1, 1):
            b.box("hard", BLACK, (0.005, 0.017, 0.0065), (side * 0.0215, 0.05, -0.19 - i * 0.0145))
        b.box("hard", BLACK, (0.018, 0.005, 0.0065), (0, 0.026, -0.19 - i * 0.0145))
    for u, y in ((-0.07, 0.04), (-0.07, 0.012), (0.14, 0.04), (0.165, 0.062), (0.335, 0.062)):
        b.ball("hard", STEEL, (0.0202, 0.0038, 0.0038), (0, y, -u), detail=8)
    clip.profile("hard", "#3b3e41", [(0.058, -0.02), (0.114, -0.02), (0.117, -0.08), (0.132, -0.152), (0.08, -0.165), (0.063, -0.08)], 0.023)
    for i in range(3):
        clip.box("hard", "#2b2d30", (0.0245, 0.004, 0.045), (0, -0.075 - i * 0.025, -0.09 - i * 0.0048), (-0.18, 0, 0))
    b.profile("matte", POLYMER, [(-0.05, 0.004), (0.0, 0.004), (-0.012, -0.05), (-0.022, -0.098),
                                 (-0.068, -0.09), (-0.052, -0.04)], 0.028, bevel=0.006)
    _trigger(b, 0.056)
    b.box("glow", VOID, (0.018, 0.002, 0.046), (0, -0.0385, -0.087))  # The empty magazine well
    b.box("matte", VOID, (0.002, 0.016, 0.06), (0.0194, 0.054, -0.045))
    b.barrel("hard", BLACK, 0.0085, 0.35, 0.54, 0.05)
    b.rounded("hard", BLACK, (0.022, 0.034, 0.03), (0, 0.056, -0.385), bevel=0.003)
    b.barrel("hard", STEEL, 0.0125, 0.53, 0.585, 0.05)
    for i in range(3):
        b.box("matte", VOID, (0.0256, 0.006, 0.006), (0, 0.05, -0.543 - i * 0.012))
    b.barrel("glow", VOID, 0.006, 0.565, 0.5855, 0.05)

    # Folding sights
    b.rounded("hard", BLACK, (0.028, 0.01, 0.026), (0, 0.089, 0.045), bevel=0.002)
    b.box("hard", BLACK, (0.01, 0.022, 0.005), (0, 0.1, 0.042))
    b.tube("hard", BLACK, 0.0125, 0.0085, 0.006, (0, 0.121, 0.042))
    b.box("hard", BLACK, (0.012, 0.024, 0.012), (0, 0.093, -0.325))
    _iron_front(b, 0.325, 0.102, 0.121)

    # Folding stock with its raised cheek rest
    b.rounded("hard", BLACK, (0.034, 0.06, 0.022), (0, 0.04, 0.1), bevel=0.004)
    b.profile("matte", POLYMER, [(-0.108, 0.07), (-0.15, 0.084), (-0.25, 0.084), (-0.262, 0.07), (-0.31, 0.07), (-0.318, 0.06),
                                 (-0.318, -0.07), (-0.295, -0.074), (-0.262, -0.036), (-0.17, 0.006), (-0.108, 0.012)], 0.036, bevel=0.006)
    b.box("matte", "#101112", (0.0372, 0.006, 0.12), (0, 0.052, 0.2))
    b.rounded("matte", "#101112", (0.036, 0.142, 0.012), (0, -0.001, 0.322), bevel=0.004)

    action.box("hard", "#a3a7ab", (0.0015, 0.013, 0.055), (0.0198, 0.054, -0.044))
    action.limb("hard", STEEL, (-0.018, 0.06, -0.135), (-0.042, 0.062, -0.135), 0.005, 0.006, 8)


GUNS = {"pistol": pistol, "rifle": rifle, "shotgun": shotgun, "m16a4": m16a4, "p90": p90, "ak47": ak47, "scarl": scarl}

# Where the left hand holds each gun: (forward, up, half the thickness there)
SUPPORT = {"pistol": (-0.018, -0.045, 0.024), "rifle": (0.27, 0.047, 0.029), "shotgun": (0.29, 0.02, 0.027),
           "m16a4": (0.27, 0.05, 0.03), "p90": (0.125, 0.012, 0.026), "ak47": (0.225, 0.038, 0.025), "scarl": (0.25, 0.048, 0.026)}
# Where the left hand takes hold of the magazine: (forward, up, turn). The P90's is on top, so it is held from the side
CLIP = {"pistol": (-0.05, -0.085, 0), "rifle": (0.118, -0.135, 0), "m16a4": (0.1, -0.13, 0), "ak47": (0.125, -0.15, 0),
        "scarl": (0.106, -0.13, 0), "p90": (0.03, 0.07, 0.25), "shotgun": (0.1, 0.012, 0)}
PORT = (0, -0.012, -0.1)  # Where shells go into the shotgun
KICK = {"shotgun": 1.4, "ak47": 0.72, "scarl": 0.52, "m16a4": 0.5, "p90": 0.36}  # Others move by 0.6


def trigger_hand(b, forward=0.0, y=0.0):
    """The right hand, wrapped around a grip, with its forearm."""
    z = -forward

    def p(px, py, pz):
        return (px, py + y, pz + z)

    b.ball("glove", GLOVE, (0.021, 0.042, 0.034), p(0.021, -0.042, 0.036), (0.2, 0, 0))
    b.ball("glove", PALM, (0.019, 0.034, 0.016), p(0.012, -0.036, 0.062), (0.2, 0, 0))
    for i in range(3):
        fy, fz = -0.03 - i * 0.02, 0.002 + i * 0.0045
        b.limb("glove", GLOVE, p(0.029, fy, fz + 0.022), p(0.021, fy, fz - 0.017), 0.0105, 0.0098, 8)
        b.limb("glove", GLOVE, p(0.021, fy, fz - 0.017), p(-0.014, fy - 0.001, fz - 0.014), 0.0098, 0.009, 8)
        b.limb("glove", GLOVE, p(-0.014, fy - 0.001, fz - 0.014), p(-0.022, fy - 0.002, fz + 0.006), 0.009, 0.008, 8)
        b.ball("matte", BLACK, (0.007, 0.009, 0.01), p(0.034, fy, fz + 0.016), detail=8)
    b.limb("glove", GLOVE, p(0.026, -0.008, 0.018), p(0.021, -0.008, -0.016), 0.01, 0.009, 8)
    b.limb("glove", GLOVE, p(0.021, -0.008, -0.016), p(0.004, -0.011, -0.027), 0.009, 0.008, 8)
    b.limb("glove", GLOVE, p(0.01, -0.004, 0.062), p(-0.019, -0.002, 0.04), 0.0112, 0.0092, 8)
    b.limb("glove", GLOVE, p(-0.019, -0.002, 0.04), p(-0.022, -0.006, 0.014), 0.0092, 0.0078, 8)
    wrist, elbow = p(0.026, -0.058, 0.072), p(0.13, -0.24, 0.34)
    _forearm(b, wrist, elbow)


def support_hand(b, forward, y, radius):
    """The left hand, cupping a handguard from below, with its forearm."""
    r = radius
    b.ball("glove", GLOVE, (0.036, 0.019, 0.047), (-0.01, y - r - 0.012, -forward + 0.005), (0, 0, -0.35))
    for i in range(4):
        z = -forward + 0.032 - i * 0.021
        b.limb("glove", GLOVE, (0.004, y - r - 0.013, z), (r + 0.008, y - r * 0.6, z - 0.004), 0.0108, 0.0098, 8)
        b.limb("glove", GLOVE, (r + 0.008, y - r * 0.6, z - 0.004), (r + 0.005, y + r * 0.4, z - 0.006), 0.0098, 0.0085, 8)
    b.limb("glove", GLOVE, (-0.03, y - r - 0.004, -forward + 0.03), (-r - 0.009, y - 0.004, -forward + 0.006), 0.0122, 0.0098, 8)
    b.limb("glove", GLOVE, (-r - 0.009, y - 0.004, -forward + 0.006), (-r - 0.006, y + 0.007, -forward - 0.02), 0.0098, 0.0082, 8)
    _forearm(b, (-0.034, y - r - 0.03, -forward + 0.055), (-0.2, y - 0.27, -forward + 0.33))


def _forearm(b, wrist, elbow):
    def along(t):
        return tuple(w + (e - w) * t for w, e in zip(wrist, elbow))

    b.limb("glove", GLOVE, wrist, along(0.16), 0.027, 0.033)
    b.limb("matte", BLACK, along(0.13), along(0.18), 0.0345, 0.0355)
    b.limb("soft", SLEEVE, along(0.2), along(1), 0.037, 0.055)
    b.limb("soft", "#686148", along(0.19), along(0.23), 0.0385, 0.039)


class ViewModel:
    """The weapon in the player's hands, drawn over the world in its own scene."""

    # Where the grip sits, relative to the camera
    HOLD = {"pistol": (0.085, -0.125, -0.47), "rifle": (0.105, -0.165, -0.3), "shotgun": (0.105, -0.145, -0.34),
            "m16a4": (0.105, -0.17, -0.3), "p90": (0.105, -0.165, -0.33), "ak47": (0.105, -0.165, -0.3), "scarl": (0.105, -0.17, -0.3)}

    # The same when aiming, with the sights on the centre of the screen: (height, distance, pitch)
    AIM = {"pistol": (-0.0575, -0.36, 0), "rifle": (-0.119, -0.15, 0), "shotgun": (-0.088, -0.2, 0),
           "m16a4": (-0.139, -0.24, 0), "p90": (-0.126, -0.1, 0), "ak47": (-0.097, -0.12, 0), "scarl": (-0.121, -0.24, 0)}

    def __init__(self, surfaces):
        self.scene = three.Scene.new()
        self.camera = three.PerspectiveCamera.new(55, 1, 0.01, 10)
        self.scene.add(three.HemisphereLight.new("#9dbdd4", "#3a2a20", 1.1))
        sun = three.DirectionalLight.new("#b9d2f2", 2.1)
        sun.position.set(-2, 3, 1.5)
        self.scene.add(sun)

        self.holder = three.Group.new()
        self.scene.add(self.holder)
        self.guns, self.actions, self.clips, self.hands = {}, {}, {}, {}
        for name, assemble in GUNS.items():
            body, action, clip, hand = Builder(), Builder(), Builder(), Builder()
            assemble(body, action, clip)
            trigger_hand(body, *((-0.055, 0.015) if name == "shotgun" else ()))
            support_hand(hand, 0, 0, SUPPORT[name][2])
            gun = body.build(surfaces)
            self.actions[name], self.clips[name], self.hands[name] = (part.build(surfaces) for part in (action, clip, hand))
            for part in (self.actions[name], self.clips[name], self.hands[name]):
                gun.add(part)
            gun.visible = False
            self.holder.add(gun)
            self.guns[name] = gun

        self.flash = three.Mesh.new(three.PlaneGeometry.new(0.26, 0.26), three.MeshBasicMaterial.new(js(
            map=_flash_texture(), transparent=True, blending=three.AdditiveBlending, depthWrite=False)))
        self.flash.visible = False
        self.holder.add(self.flash)
        self.flash_time = 0
        self.since_shot = 9
        self.kick = 0
        self.lower = 1
        self.reload_tilt = 0
        self.bob = 0
        self.current = None
        self.pull = 0  # Of the bolt, by hand
        self.shells = 0  # To load, if the gun takes shells
        self.emptied = False
        self.progress = 0  # Through the reload

    def show(self, weapon):
        for name, gun in self.guns.items():
            gun.visible = name == weapon
        self.current = weapon
        self.lower = 1
        self.since_shot = 9
        self.progress = self.reload_tilt = 0
        self.emptied = False
        self._handle(0)

    def reload(self, rounds, emptied):
        self.shells = rounds if self.current == "shotgun" else 0
        self.emptied = emptied
        self.progress = 0

    def _handle(self, t):
        """Put the left hand and the magazine or shell where they belong, `t` of the way through a reload."""
        name = self.current
        forward, y, _ = SUPPORT[name]
        rest = (0, y, -forward)
        hold_forward, hold_y, turn = CLIP[name]
        clip, hand = self.clips[name], self.hands[name]
        self.pull = 0
        if name == "shotgun":
            grab, away, pushed = load_shells(t, max(1, self.shells))
            clip.visible = 0 < t and grab > 0.5 and pushed < 0.98
            px, py, pz = PORT
            x, y, z = px - 0.05 * away, py - 0.2 * away, pz + 0.13 * away
            clip.position.set(x, y + 0.02 * pushed, z - 0.05 * pushed)
            # The shell sits on the fingertips
            held = (x - 0.008, y - 0.006, z + 0.03 - 0.018 * pushed)
        else:
            grab, out, self.pull = swap_magazine(t)
            first, then = min(1, out / 0.35), max(0, (out - 0.35) / 0.65)
            if name == "p90":  # Lifted off the top, then away to the left
                move = (-0.05 * first - 0.22 * then, 0.045 * first - 0.36 * then, 0.04 * then)
            else:
                move = (-0.1 * then, -0.1 * first - 0.24 * then, 0.024 * first + 0.1 * then)
            clip.position.set(*move)
            clip.rotation.set(0, 0, -0.5 * then)
            beside = -0.05 if name == "p90" else 0
            held = (move[0] + beside, hold_y + move[1], move[2] - hold_forward)
        hand.position.set(*(a + (b - a) * grab for a, b in zip(rest, held)))
        hand.rotation.set(0, 0, turn * grab)

    def fired(self):
        self.kick = min(1.4, self.kick + KICK.get(self.current, 0.6))
        self.flash_time = 0.045
        self.since_shot = 0
        forward, y = MUZZLE[self.current]
        self.flash.position.set(0, y, -forward - 0.02)
        self.flash.rotation.z = self.bob * 7 + self.kick * 5

    def _action_travel(self):
        """How far back the slide or bolt is, in metres."""
        length, time = {"pistol": (0.036, 0.09), "shotgun": (0.055, 0.16)}.get(self.current, (0.03, 0.09))
        return length * max(self.pull if self.emptied else 0, 1 - self.since_shot / time, 1 if self._locked_back() else 0)

    def _locked_back(self):
        """The pistol's slide stays back once it is empty, until a new magazine is in."""
        return self.current == "pistol" and self.emptied and 0 < self.progress < 0.84

    def update(self, dt, speed, grounded, reloading, sights):
        """`reloading` runs from 0 to 1, or is None. Returns the reload's sounds to play now."""
        sounds = []
        if reloading is None:
            if self.progress:  # Finished, so everything is back in place
                self.progress = 0
                self.emptied = False
                self._handle(0)
        else:
            sounds = [c for c in cues(self.progress, reloading, self.shells) if c != "bolt" or self.emptied]
            self.progress = reloading
            self._handle(reloading)
        busy = reloading is not None and reloading < 0.9
        self.since_shot += dt
        self.kick -= self.kick * min(1, 12 * dt)
        self.lower += (0 - self.lower) * min(1, 10 * dt)
        self.reload_tilt += ((1 if busy else 0) - self.reload_tilt) * min(1, 9 * dt)
        if grounded:
            self.bob += dt * speed * 1.5
        s = sights * sights * (3 - 2 * sights)  # Ease in and out
        hip = 1 - s
        sway = min(speed / 6, 1.4) * 0.009 * (1 - 0.9 * s)
        x, y, z = self.HOLD[self.current]
        aim_y, aim_z, aim_pitch = self.AIM[self.current]
        x, y, z = x * hip, y * hip + aim_y * s, z * hip + aim_z * s
        tilt = self.reload_tilt
        self.holder.position.set(
            x + sin(self.bob) * sway,
            y - abs(sin(self.bob)) * sway - self.lower * 0.2 + tilt * (0.055 if self.current == "pistol" else 0.1),
            z + self.kick * 0.045 - tilt * (0 if self.current == "pistol" else 0.13),
        )
        self.holder.rotation.set(
            self.kick * 0.07 * (1 - 0.85 * s) - self.lower * 0.7 + tilt * 0.25 + aim_pitch * s,
            0.05 * hip + tilt * 0.3, -tilt * 0.45)
        self.flash.scale.setScalar(1 - 0.5 * s)
        self.actions[self.current].position.z = self._action_travel()
        self.flash_time -= dt
        self.flash.visible = self.flash_time > 0
        return sounds


def _flash_texture():
    canvas = document.createElement("canvas")
    canvas.width = canvas.height = 128
    ctx = canvas.getContext("2d")
    ctx.translate(64, 64)
    for i in range(7):
        ctx.rotate(2 * pi / 7)
        reach = 60 if i % 2 else 40
        ray = ctx.createLinearGradient(0, 0, reach, 0)
        ray.addColorStop(0, "rgba(255,220,140,.9)")
        ray.addColorStop(1, "rgba(255,110,20,0)")
        ctx.fillStyle = ray
        ctx.beginPath()
        ctx.moveTo(0, -9)
        ctx.lineTo(reach, 0)
        ctx.lineTo(0, 9)
        ctx.fill()
    core = ctx.createRadialGradient(0, 0, 0, 0, 0, 30)
    core.addColorStop(0, "rgba(255,255,235,1)")
    core.addColorStop(0.4, "rgba(255,200,100,.7)")
    core.addColorStop(1, "rgba(255,120,30,0)")
    ctx.fillStyle = core
    ctx.fillRect(-64, -64, 128, 128)
    texture = three.CanvasTexture.new(canvas)
    texture.colorSpace = three.SRGBColorSpace
    return texture
