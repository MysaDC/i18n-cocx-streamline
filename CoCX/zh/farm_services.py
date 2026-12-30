"""Project farm item labels and companion stats without translating inventory keys."""


def apply(c, patch, addhan, *, extras=True):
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
