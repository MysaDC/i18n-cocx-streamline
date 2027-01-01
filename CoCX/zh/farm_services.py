"""Project farm item labels and companion stats without translating inventory keys."""


def work_assignments(patch):
    # "Go Camp" sends the companion back; the player stays at the farm.
    for scene, name in (("IzmaScene", "Izma"), ("IsabellaFollowerScene", "Isabella")):
        patch(f'classes/Scenes/NPCs/{scene}.as',
              (', sendToFarm);',
               f', sendToFarm).hint("让 {name} 去农场帮忙。之后可在农场的「恋人」菜单找到她。");'),
              (', backToCamp);',
               f', backToCamp).hint("让 {name} 回营地。你仍留在农场。");'))

    # The daily balance includes Ceani's share. Apply the zero floor only
    # after the change in crew, just as the midnight deposit does.
    for scene in ("AuroraFollower", "IzmaScene"):
        patch(f'classes/Scenes/NPCs/{scene}.as',
              ('private function sendToFishery():void',
               r"""private function fisheryWorkHint(change:int):String {
    var daily:Number = camp.FisheryDailyProduction();
    var workers:int = camp.FisheryWorkersCount();
    var catchPerWorker:int = flags[kFLAGS.CAMP_UPGRADES_FISHERY] >= 2 ? 6 : 5;
    return "渔场人手：" + workers + " → " + (workers + change) + " / " + camp.FisheryMaxWorkersCount()
        + "。每天入库：" + Math.max(0, daily) + " → " + Math.max(0, daily + change * catchPerWorker) + " 条鱼。"
        + (flags[kFLAGS.CEANI_FOLLOWER] > 0 ? "\n每天先留 5 条给 Ceani，剩余的才入库。" : "");
}

private function sendToFishery():void"""),
              (', sendToFishery);', ', sendToFishery).hint(fisheryWorkHint(1));'),
              (', backFromFishery);', ', backFromFishery).hint(fisheryWorkHint(-1));'))


def apply(c, patch, addhan, *, extras=True):
    work_assignments(patch)
    patch('classes/Scenes/Places/Farm/FarmCorruption.as',
          ('+ nippleDescript(0) +', '+ Han.phrase(nippleDescript, 0) +'))
    patch('classes/Scenes/NPCs/MarbleScene.as',
          ('return addButton(num, item.shortName, fun)',
           'return addButton(num, Han.tr(item.shortName, "item"), fun)'))

    if extras:
        # Both cleanup choices share this otherwise unfinished branch.
        patch('classes/Scenes/NPCs/LatexGirl.as',
              ('gooHappiness(2);\n\t\tadvanceMinutes(30);\n\t\t;',
               'gooHappiness(2);\n\t\tadvanceMinutes(30);\n\t\tdoNext(feedLatexy);'))
    # Describe the item selected by the visitor. The v3 handler prints the
    # result before writing the new type, when gooCock() still shows the old one.
    patch('classes/Scenes/NPCs/LatexGirl.as',
          ('return BreastStore.breastDescript(gooTitSize());',
           'return Han.phrase(BreastStore.breastDescript, gooTitSize());'),
          ('return Appearance.cockDescription(CockTypesEnum.ParseConstantByIndex(flags[kFLAGS.GOO_DICK_TYPE]),',
           '''var kind:* = flags[kFLAGS.GOO_DICK_TYPE];
    return Han.phrase(Appearance.cockDescription, kind is CockTypesEnum ? kind : CockTypesEnum.ParseConstantByIndex(kind),'''),
          ('return addButton(num,item.shortName,latexyEatsADickItem,item)',
           '''var effect:String;
    if (item == consumables.GROPLUS) effect = "长度增加 " + Han.dimension(3) + "。";
    else if (item == consumables.REDUCTO) effect = "长度缩至原来的 66%，取整后为 " + Han.dimension(Math.round(flags[kFLAGS.GOO_DICK_LENGTH] * .66)) + "。";
    else effect = (flags[kFLAGS.GOO_DICK_LENGTH] > 0 ? "变为" : "长出") + latexItemResult(item) + "。";
    return addButton(num,Han.tr(item.shortName,"item"),latexyEatsADickItem,item)
        .hint("消耗一份。" + effect)'''),
          ('private function latexyEatsADickItem(item:ItemType):void {',
           '''private function latexItemResult(item:ItemType):String {
    if (item == consumables.CANINEP) return "犬型阴茎";
    if (item == consumables.EQUINUM || item == consumables.MINOBLO) return "马型阴茎";
    if (item == consumables.P_DRAFT) return "人类型阴茎";
    if (item == consumables.W_FRUIT) return "猫型阴茎";
    if (item == consumables.INCUBID) return "恶魔型阴茎";
    return gooCock();
}
private function latexyEatsADickItem(item:ItemType):void {'''),
          ('outputText(gooCock() + Han.scene("!</b>","NPCs/LatexGirl"));',
           'outputText(latexItemResult(item) + Han.scene("!</b>","NPCs/LatexGirl"));'),
          (',niceGuysTakeLatexHome);',
           ',niceGuysTakeLatexHome).hint("带她回营地需要智力至少 60，或力量至少 60 且体质至少 40。");'),
          (',feedLatexyCumDirectly).disableIf(',
           ',feedLatexyCumDirectly).hint("服从度低于 60% 时，她不会听令停下。").disableIf('),
          (',feedLatexyGirlCumDirect).disableIf(',
           ',feedLatexyGirlCumDirect).hint("服从度低于 60% 时，她不会听令停下。").disableIf('),
          (',tryToAssertMaleDomWhileLatexGooDrains);',
           ',tryToAssertMaleDomWhileLatexGooDrains).hint("力量不足 40 时必定失败。力量达到 80 时必定成功。");'),
          (',assertControlOverCuntDrainingLatexGoo);',
           ',assertControlOverCuntDrainingLatexGoo).hint("力量不足 40 时必定失败。力量达到 80 时必定成功。");'),
          (',feedLatexySomeMilk)',
           ',feedLatexySomeMilk).hint("耗时 30 分钟。心情 +5%，服从度 +3%，恢复的体液量随泌乳量增加。")'),
          (',setLatexysBustSize);',
           ',setLatexysBustSize).hint("需要服从度至少 60%。不足时提出要求会降低 2% 服从度。");'),
          (', changeGooDick);',
           ', changeGooDick).hint("需要服从度至少 60% 或心情至少 70%。不满足时提出要求会降低 3% 服从度。");'),
          (',minotaurCumFeedingGoo, true)',
           ',minotaurCumFeedingGoo, true).hint("消耗一瓶牛头人精液。体液 +20%，心情 +15%，服从度 −1%。耗时 30 分钟。")'),
          (',minotaurCumFeedingGoo, false)',
           ',minotaurCumFeedingGoo, false).hint(gooObedience() < 40 && gooFluid() >= 66 ? "她会拒绝。仍消耗一瓶牛头人精液，服从度 −5%，心情 −3%。" : "消耗一瓶牛头人精液。体液 +20%，心情 +15%，服从度 +5%。耗时 30 分钟。")'))
