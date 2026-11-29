"""Worm gear train 1:360 (worm -> 24t, 8t -> 24t, 8t -> 40t) on two Technic beams."""

from cadbuildr.foundation import show

from cadbuildr_projects.lego.technic import WormGearTrain

train = WormGearTrain(worm_angle=0.0)
for item in train.check():
    if item["severity"] != "info":
        print(item["message"])
print(f"ratio 1:{1 / train.ratio:.0f}")
show(train)
