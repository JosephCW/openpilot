from openpilot.system.ui.widgets.scroller import NavScroller
from openpilot.selfdrive.ui.mici.widgets.button import BigParamControl, BigMultiParamToggle, GreyBigButton
from openpilot.selfdrive.ui.ui_state import ui_state

# (label, param, description) for each on/off toggle, in the order they appear on the page
TOGGLES = [
  ("greeting at startup", "DriveNarrationGreeting", "A short greeting when you set off."),
  ("say the time", "DriveNarrationTime", "Announce the time on the quarter hour and when you park."),
  ("lead car", "DriveNarrationLeadCar", "Lead car slowing, stopped, pulling away, moving, and waiting for it."),
  ("following distance", "DriveNarrationFollow", "Giving more room or closing the gap when the distance changes."),
  ("cut-ins and merges", "DriveNarrationCutin", "A car cutting in, or merging in from the side."),
  ("curves", "DriveNarrationCurve", "Easing off for a curve ahead."),
  ("speed limit", "DriveNarrationSpeedLimit", "Slowing to match the speed limit."),
  ("stop signs and lights", "DriveNarrationStops", "Stop signs, a stop planned ahead, full stop made, and the light going green."),
  ("set speed changes", "DriveNarrationSetSpeed", "When you change the set speed."),
  ("lane lines faded", "DriveNarrationLanes", "Following the road when the lane lines fade out."),
  ("eyes on the road", "DriveNarrationEyes", "A nudge when you look away from the road too long."),
  ("lane-change nudge", "DriveNarrationLaneNudge", "Prompt to nudge the wheel when a lane change is waiting."),
  ("mode changes", "DriveNarrationMode", "When experimental or chill mode is switched on the road."),
]


class NarrationLayoutMici(NavScroller):
  def __init__(self):
    super().__init__()

    self._master = BigParamControl("drive narration", "DriveNarration",
                                   description="Speak and show what sunnypilot is doing as it drives.\n" +
                                               "Captions and voice always hide under sunnypilot's own alerts.")
    self._speak = BigParamControl("speak aloud", "DriveNarrationVoice",
                                  description="Say the captions out loud. Off: captions show on screen, no voice.")
    self._controls = [BigParamControl(label, param, description=desc) for label, param, desc in TOGGLES]
    self._voice_pick = BigMultiParamToggle("voice", "DriveNarrationVoiceId",
                                           ["voice a", "voice b", "voice c", "voice d"],
                                           description="Which voice speaks the lines.")

    self._scroller.add_widgets([
      self._master,
      self._speak,
      *self._controls,
      self._voice_pick,
      GreyBigButton("render the voices", "Run  python3 tools/narration/make_clips.py  on the comma while it's\n"
                                         "online (once). Until then a chime plays in place of each line."),
    ])

    # keep the on-screen state in step with the params when the page is opened (external changes, first-run seeding)
    self._refresh_toggles = ([("DriveNarration", self._master), ("DriveNarrationVoice", self._speak)] +
                             [(param, ctrl) for (_, param, _), ctrl in zip(TOGGLES, self._controls, strict=True)])

  def show_event(self):
    super().show_event()
    for key, item in self._refresh_toggles:
      item.set_checked(ui_state.params.get_bool(key))
