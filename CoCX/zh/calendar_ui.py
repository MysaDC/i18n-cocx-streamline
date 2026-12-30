"""Number agreement in the Winterfest camp scenes."""


def apply(c, patch, addhan):
    # The original reuses Jojo's button text for Amily's fireside embrace.
    patch('classes/Scenes/Holidays.as',
          ('addButton(1, Han.scene("Ride Cock","Holidays"), makeOutWithPureMouseWaifu);',
           'addButton(1, "拥吻", makeOutWithPureMouseWaifu);'))
    # Other scenes in this file also emit bare English suffixes. Only
    # plural people take 们; the singular verb "listens" has its own suffix.
    patch('classes/Scenes/Holidays.as',
          ('if (SceneLib.camp.companionsCount() > 1) outputText("s");',
           'if (SceneLib.camp.companionsCount() > 1) outputText("们");'),
          ('if (flags[kFLAGS.MARBLE_KIDS] > 1) outputText("s");',
           'if (flags[kFLAGS.MARBLE_KIDS] > 1) outputText("们");'),
          ('if (flags[kFLAGS.MARBLE_KIDS] == 1) outputText("s");',
           'if (flags[kFLAGS.MARBLE_KIDS] == 1) outputText("着");'))

    # "they" is also used for non-human objects in the Halloween story.
    path = c / 'classes/Scenes/Holidays.as'
    before, marker, camp = path.read_text(encoding='utf-8-sig').partition(
        'public function processJackFrostEvent():void')
    before = before.replace('outputText("they");', 'outputText("它们");')
    camp = camp.replace('outputText("they");', 'outputText("她们");')
    text = before + marker + camp
    for test in ('> 1', '== 1'):
        text = text.replace('if (player.cockTotal() ' + test + ') outputText("s");', '')
    addhan(path, text)
