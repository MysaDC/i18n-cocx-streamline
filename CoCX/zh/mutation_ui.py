"""Shared Chinese text for the mutation database and the injection menu."""
from pathlib import Path


def _database(text):
    # Report occupied slots, capacity and number of known entries separately.
    # maxTotalMutationsInSlot includes the human and bio-lab bonuses.
    start = text.index('var mutationCount:int = 1', text.index('function mutationsDatabase('))
    end = text.index('function mutationsDBSlot(', start)
    text = text[:start] + r'''outputText("常规部位各有 " + player.maxTotalMutationsInSlot(IMutationPerkType.SLOT_HEART) +
                " 个突变槽，适应性有 " + player.maxTotalMutationsInSlot(IMutationPerkType.SLOT_ADAPTATIONS) +
                " 个。提升已有突变的阶位不额外占槽。\n");
            outputText(settings.mutationsSpoiler || EvangelineFollower.EvangelineAffectionMeter >= 3
                ? "找 Evangeline 咨询内在突变。\n" : "找一位专门研究变异药剂的炼金术师。\n");
            outputText("在「设置 → 便捷功能」开启「突变助手」可查看未获得的突变和条件。将「内在突变详情」设为「详细」可对照各阶效果。\n\n");
            outputText("<b>部位　已占用 / 槽位上限　可选种类</b>\n");
            for each (var bodyPart:String in IMutationPerkType.SlotList) {
                var used:int = player.countMutationsInSlot(bodyPart);
                var capacity:int = player.maxTotalMutationsInSlot(bodyPart);
                var choices:int = IMutationsLib.mutationsArray(bodyPart).length;
                var total:String = settings.mutationsSpoiler || choices == used ? choices + " 种" : "？";
                outputText(Han.tr(IMutationPerkType.Slots[bodyPart].name,"perk") + "　" +
                    (used > capacity ? "[font-dred]" : "[font-green]") + used + "[/font] / " + capacity + "　" + total + "\n");
            }
        }

        ''' + text[end:]
    start = text.index('public function mutationsDatabaseVerify(')
    end = text.index('public var preferOld:', start)
    return text[:start] + r'''public function mutationsDatabaseVerify(mutationsArray:Array):void {
        for each (var mutation:IMutationPerkType in mutationsArray) {
            var tier:int = player.perkv1(mutation);
            if (!tier && !settings.mutationsSpoiler) {
                outputText("\n？？？　尚未获得\n");
                continue;
            }
            outputText("\n<b>" + Han.tr(mutation.name(),"perk") + "</b>　" +
                (tier ? "[font-green]已获得" : "[font-red]未获得") + "[/font]　" + tier + " / " + mutation.maxLvl + " 阶\n");
            if (settings.mutationsSpoiler && tier < mutation.maxLvl) {
                mutation.pReqs();
                outputText((tier ? "升阶条件\n" : "获取条件\n") + mutation.mutationConditions(true) + "\n");
            }
            if (settings.mutationsSpoiler && player.perkv3(mutation) == 1) outputText("这项突变已强化，属性加成更高。\n");
            if (settings.mutationsSpoiler && settings.imdbDetails) {
                for (var n:int = 1; n <= mutation.maxLvl; n++) {
                    outputText("<b>第 " + n + " 阶" + (n == tier ? "（当前）" : "") + "</b>　" + mutation.tierText(n) + "\n");
                }
            } else {
                if (tier) outputText("当前效果：" + mutation.tierText(tier) + "\n");
                if (settings.mutationsSpoiler && tier < mutation.maxLvl) {
                    outputText("第 " + (tier+1) + " 阶：" + mutation.tierText(tier+1) + "\n");
                }
            }
        }
        outputText("\n");
    }

    ''' + text[end:]


def _clinic(text):
    # Keep the original availability predicate, fee flag and callback. In
    # v3 the double-ichor path can run even if ordinary requirements pass.
    start = text.index('bdDesc = mutations.desc();', text.index('function mutationsAssistant('))
    end = text.index('if (bdFunc is Function)', start)
    text = text[:start] + '''}
            bdDesc = mutations.treatmentHint(bdFunc is Function, GoM == 1, mutagenBypass,
                GoM == 1 ? player.gems : player.itemCount(useables.E_ICHOR));
            ''' + text[end:]
    text = text.replace('bd.add(mutations.name()', 'bd.add(Han.tr(mutations.name(),"perk")')
    # costTaker clears the earlier acquisition text, then shows its own
    # confirmation. Use the same new tier in both places.
    text = text.replace(r'outputText(Han.scene("\n\n<b>You now have ","NPCs/EvangelineFollower")+ mutations.name() + Han.scene(".</b>","NPCs/EvangelineFollower"));',
                        r'outputText("\n\n<b>" + mutations.mutationResult() + "</b>");')
    text = text.replace('IMutationsGemsOrMutagen, 1).disableIf(',
                        'IMutationsGemsOrMutagen, 1).hint("每次注射收取 500 颗宝石。现有 " + player.gems + " 颗。").disableIf(')
    return text.replace('IMutationsGemsOrMutagen, 2).disableIf(',
                        'IMutationsGemsOrMutagen, 2).hint("灵髓可以绕过部分条件。即使满足常规条件，也可能消耗 2 瓶。现有 " + player.itemCount(useables.E_ICHOR) + " 瓶。").disableIf(')


def apply(c, patch, addhan):
    folder = c / 'classes'
    # Player.orgasm increments v2 for the "Dick" result. The requirement
    # compares against pLvl, but the original caption prints twice pLvl.
    patch('classes/IMutations/HellHoundFireBallsMutation.as',
          ('"Rapes with dick: "+player.perkv2(this)+"/"+pLvl*2',
           '"习得后阴茎高潮次数：" + player.perkv2(this) + " / " + pLvl'),
          ('+(pTier >= 4?"":Han.tr(" half","perk"))+Han.tr(" the number of werewolves you may control. ()","perk")',
           '+ (pTier >= 4 ? "狼群人数上限。" : "狼群人数上限的一半。")'))
    path = folder / 'IMutationPerkType.as'
    text = path.read_text('utf-8-sig')
    helpers = Path(__file__).with_name('MutationText.asinc').read_text('utf-8')
    a = text.index('public function explainBuffs(')
    b = text.index('public function pBuffs(', a)
    text = text[:a] + helpers + '\n        ' + text[b:]
    text = text.replace('EngineCore.outputText(mutations.evolveText());',
                        'EngineCore.outputText(Han.tr(mutations.evolveText(),"perk"));')
    text = text.replace('Han.tr(" <b>Acquired ") + mutations.name() + Han.tr("!</b>")',
                        '" <b>" + mutations.mutationResult() + "</b>"')
    text = text.replace('+ this.name());', '+ Han.tr(this.name(),"perk"));')
    addhan(path, text)
    for path, fn in [(folder / 'display/PerkMenu.as', _database),
                     (folder / 'Scenes/NPCs/EvangelineFollower.as', _clinic)]:
        addhan(path, fn(path.read_text('utf-8-sig')))
