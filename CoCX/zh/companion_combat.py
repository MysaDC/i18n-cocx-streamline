# Party-turn messages and the tamer's battle roster (display only).


def _party(patch):
    # Some companion callbacks in v3 contain nothing but blank lines.
    # Do not describe those turns, the initial stance or a heal as attacks.
    patch('classes/Scenes/Combat/CombatUI.as',
          ('outputText(Han.tr("Your follower attacks...","combat"));',
           """var who:String = companionName == "Midoka" ? SceneLib.midokaScene.MidokaName : companionName;
            var waiting:Boolean = ["Diana", "Diva", "Siegweird", "Galia", "Stella", "Sythril", "Ecihtel"].indexOf(companionName) >= 0;
            outputText(Han.tr("Your follower attacks...","combat") + who + (waiting ? " 本轮没有出手。" : ""));"""))

    # The ghoul's name and the target's name each belong in the sentence
    # once. The claw hit prints damage before the conditional bleed notice.
    servant = 'flags[kFLAGS.GHOULISH_VAMPIRE_SERVANT_NAME]'
    possessive = '(SceneLib.ghoulishVampireServant.ghoulGender()?Han.tr("her","combat"):Han.tr("his","combat"))'
    patch('classes/Scenes/Combat/CombatFollowersActions.as',
          ('+' + possessive + '+Han.tr(" clawed hand.', '+Han.tr(" clawed hand.'),
          ('outputText(Han.tr(" profusely","combat"));', 'outputText("伤口血流不止！");'),
          ('outputText(".");', ''),
          ('+' + servant + '+Han.tr(" tries to get in a vicious bite!', '+Han.tr(" tries to get in a vicious bite!'),
          ('+(monster.hasCock()?Han.tr("his","combat"):Han.tr("her","combat"))+Han.tr(" flesh to extract',
           '+Han.tr(" flesh to extract'),
          ('+' + possessive + '+Han.tr(" victim! ","combat")', ''),
          # Midoka is a save key. Use the chosen name even on the first turn.
          ('outputText(Han.tr("Midoka her fists', 'outputText(SceneLib.midokaScene.MidokaName + Han.tr("Midoka her fists'),
          ('outputText(Han.tr("Midoka remains steady', 'outputText(SceneLib.midokaScene.MidokaName + Han.tr("Midoka remains steady'),
          (r'outputText(Han.tr("[midokaname] attack 3\n","combat"));',
           r'outputText(Han.tr("[midokaname] attack 3\n","combat").replace(/\n$/, ""));'),
          ('if (monster.lustVuln > 0) monster.teased(monster.lib/5, true);',
           """if (monster.lustVuln > 0) monster.teased(monster.lib/5, true);
            else outputText("对方不受挑逗影响。");"""),
          # The minion damage helpers already print each hit with its type.
          # In particular, Nadia's final number is not a total for six hits.
          *((f'outputText(Han.tr("{end}\\n\\n","combat"));', r'outputText("\n\n");')
            for end in ('damage!', ' damage!', ' damage.')),
          # The third parameter only requests the normal damage readout.
          (r'Han.tr(" on fire!\n\n","combat"));', 'Han.tr(" on fire!","combat"));'),
          ('doMinionFireDamage(damage2);', r'doMinionFireDamage(damage2, true, true); outputText("\n");'),
          (r'outputText(Han.tr(".\n\n","combat"));', r'outputText("。\n\n");'),
          ('Han.tr("<b>([font-heal]+","combat")', '"<b>（[font-heal]+"'))


def _tamed(patch):
    # v3 offers manual commands for slots 1–9 and 10–18. The two outer
    # arrows lead to pages with only a return button. Keep those callbacks.
    roster = []
    guarding = []
    for slot in range(1, 21):
        effect = f'StatusEffects.TamedMonster{slot:02}'
        name = f'Han.enemy(this, flags[kFLAGS.TAMED_{slot:02}_NAME])'
        value = f'player.statusEffectv2({effect})'
        hp = f'Han.tr("<b>Tamed Monster No.{slot} HP:</b> ","combat")'
        page = 1 if slot <= 9 else 2
        note = (' + "　不能手动指挥"' if slot > 18 else
                f' + (player.statusEffectv3({effect}) > 0 ? "　可对空" : "")'
                f' + ({value} > 0 ? "　可施法" : "")')
        roster.append((
            f'if (player.hasStatusEffect({effect})) outputText({hp}+(100-{value})+"%");',
            f'if (page == {page} && player.hasStatusEffect({effect})) '
            f'outputText("\\n" + {hp} + {name} + "　生命值 " + (100 - {value}) + "%"{note});'))
        # Player names only slots 1–4 in the interception message.
        if slot > 4:
            guarding.append(f'if (flags[kFLAGS.TAMED_MONSTER_PROTECTING] == {slot}) outputText({name});')
        if slot <= 18:
            roster.append((f'"No.{slot}", tamedMonstersActionMenu, {slot},',
                           f'"{slot}号", tamedMonstersActionMenu, {slot},'))
            roster.append((f'"No.{slot}", "You do not have Monster No.{slot} tamed."',
                           f'"{slot}号", Han.tr("You do not have Monster No.{slot} tamed.","combat")'))
        # addButtonIfTrue receives raw text while plain .hint already uses Han.tr.
        for hint in (f'Command tamed monster No.{slot} to cast magic bolt.',
                     f'Command tamed monster No.{slot} to protect you.',
                     f'Tamed monster No.{slot} has not yet fully recovered.'):
            roster.append((f'"{hint}"', f'Han.tr("{hint}","combat")'))
    guard_result = 'outputText(Han.tr(" shields you, enduring several strikes from your opponent."));'
    patch('classes/Player.as', (guard_result, '\n'.join(guarding + [guard_result])))
    patch('classes/Scenes/Combat/CombatTamedMonstersActions.as', *roster,
          ('public function tamedMonstersActionMenu(no:Number, page:Number):void {',
           r"""public function tamedMonstersActionMenu(no:Number, page:Number):void {
            outputText("\n\n给 " + no + " 号驯兽下达指令。近战和魔法箭都会结束你的行动。");"""),
          ('public function tamedMonstersMenu(page:int = 1):void {',
           r"""public function tamedMonstersMenu(page:int = 1):void {
            outputText("\n\n" + (!SceneLib.campMakeWinions.playerAlreadyHaveAnyTamedMonster() ? "你还没有驯兽。" : page == 1 ? "选择驯兽（1～9 号）" : page == 2 ? "选择驯兽（10～18 号）"
                : "本页没有指令。请点「返回」回到战斗菜单。"));"""),
          ('addButton(11, "Prev", tamedMonstersMenu, page + 1);',
           'addButton(11, "10～18号", tamedMonstersMenu, page + 1);'),
          ('addButton(11, "Prev", tamedMonstersMenu, page - 1);',
           'addButton(11, "1～9号", tamedMonstersMenu, page - 1);'),
          *((f'addButton(10, "Next", tamedMonstersMenu, page {sign} 1);',
             f'addButton(10, "空页", tamedMonstersMenu, page {sign} 1).hint("这一页没有驯兽指令，只能返回战斗菜单。");')
            for sign in ('-', '+')),
          # The original Protect gate checks for an existing guard first.
          # An enabled command replaces that guard; it does not add another.
          ('"Protect", curry(tamedMonsterProtect,', '"换防", curry(tamedMonsterProtect,'),
          ('"Protect", "You already commanded one of the tamed monsters to protect you."',
           '"换防", Han.tr("You already commanded one of the tamed monsters to protect you.","combat")'),
          ('"Your tamed monster can’t spellcast."',
           'Han.tr("Your tamed monster can’t spellcast.","combat")'),
          ('"Your tamed monster can’t attack flying enemies."',
           'Han.tr("Your tamed monster can’t attack flying enemies.","combat")'),
          ('"M.Bolt", curry(tamedMonsterAttackMagic,', '"魔法箭", curry(tamedMonsterAttackMagic,'),
          ('"Attack", curry(tamedMonsterAttackMelee,', '"近战", curry(tamedMonsterAttackMelee,'),
          ('outputText(Han.tr("Your tamed ","combat"));',
           'outputText(no + " 号驯兽「");'),
          ('outputText(Han.tr("Your command tamed ","combat"));',
           'outputText("你改派 " + no + " 号驯兽「");'),
          ('outputText(Han.tr(" attacks [themonster]. ","combat"));',
           """outputText("」" + Han.tr(" attacks [themonster]. ","combat")
                + (repeat > 0 ? "共攻击 " + (1 + Math.ceil(repeat)) + " 次。" : ""));"""),
          ('outputText(Han.tr(" shoot a magic bolt toward [themonster]. ","combat"));',
           """outputText("」" + Han.tr(" shoot a magic bolt toward [themonster]. ","combat")
                + (repeat > 0 ? "共发射 " + (1 + Math.ceil(repeat)) + " 枚。" : ""));"""),
          ('outputText(Han.tr(" to protect you from next enemy attack.","combat"));',
           'outputText("」" + Han.tr(" to protect you from next enemy attack.","combat"));'))


def apply(c, patch, addhan):
    _party(patch)
    _tamed(patch)
