"""Keep the offline portrait model alive between body edits and race previews."""


def apply(patch):
    # The editor asks appearance() for a fresh drawing on every input.
    patch('classes/PlayerAppearance.as',
          ('if (CoC.instance.gameSettings.charviewEnabled) {\n\t\t\tmainViewManager.showPlayerDoll(debug);',
           'if (debug || CoC.instance.gameSettings.charviewEnabled) {\n\t\t\tmainViewManager.showPlayerDoll(false);'))

    # Register embed classes, not bitmaps. Loading the UI icons shouldn't
    # construct the atlases of both models before the player has picked one.
    # An explicit external load can still replace a cached bitmap as before.
    patch('coc/view/CoCLoader.as',
          ('// [path:String]=>BitmapData', '// [path:String] => embedded Class or cached BitmapData'),
          ('var o:BitmapData = c ? ((new c() as Bitmap).bitmapData) : null;\n\t\tif (o) IMAGE_BUNDLE[key] = o;',
           'if (c) IMAGE_BUNDLE[key] = c;'),
          ('if (path in IMAGE_BUNDLE) {',
           '''if (path in IMAGE_BUNDLE) {
                var asset:Class = IMAGE_BUNDLE[path] as Class;
                if (asset) IMAGE_BUNDLE[path] = (new asset() as Bitmap).bitmapData;'''))

    # Use the bundled XML and art for the offline viewer. ImageManager's
    # optional scene pack is independent of the character model.
    for owner in ('MainMenu', 'GameSettings'):
        patch('classes/' + owner + '.as',
              ('mainView.charView.reload();', 'mainView.charView.ensureModel();'))
    patch('coc/view/CharView.as',
          ('import flash.utils.getTimer;', 'import flash.utils.getTimer;\nimport flash.utils.Dictionary;'),
          ('private var loading:Boolean;',
           '''private var loading:Boolean;
    private var modelIndex:int = -1;
    private var generation:uint = 0;
    private var impBody:Boolean = false;

    public function ensureModel():void {
        if (modelIndex != CoC.instance.settings.charviewModel || (!loading && !isLoaded()))
            reload("internal");
    }'''),
          ('loaderLocation = location;\n\t\tif (loading) return;',
           '''loaderLocation = location;
        modelIndex = CoC.instance.settings.charviewModel;
        const request:uint = ++generation;'''),
          ('CoCLoader.loadText(CoC.instance.settings.charviewModel == 0 ?',
           'CoCLoader.loadText(modelIndex == 0 || impBody ?'),
          # Both XMLs select the same full-body override, but extra2.png's
          # imp cell is empty, as are its matching wing and face layers.
          # Use the final layer decision (including previews and overrides),
          # not the player's horns alone. Never change the model preference.
          ('scaleX = scaleY = scale;\n        fitFrame = raceFrame != null;',
           '''var showImp:Boolean = composite.isVisible("fullbodyBg/imp");
        if (showImp != impBody) {
            impBody = showImp;
            if (modelIndex != 0) {
                reload("internal");
                pendingRedraw = true;
                return;
            }
        }
        scaleX = scaleY = scale;
        fitFrame = raceFrame != null;'''),
          ('function (success:Boolean, result:String, e:Event):void {',
           '''function (success:Boolean, result:String, e:Event):void {
                if (request != generation) return;'''),
          ('CoCLoader.loadImage(path, function (success:Boolean, result:BitmapData, e:Event):void {',
           '''const request:uint = generation;
        CoCLoader.loadImage(path, function (success:Boolean, result:BitmapData, e:Event):void {
            if (request != generation) return;'''),
          ('ss_loaded++;\n\t\t\t\tif (pendingRedraw) redraw();',
           'ss_loaded++;\n                if (ss_loaded == ss_total) loadLayers(xml);'),
          ('this.sprites       = {};',
           '''graphics.clear();
        if (composite) composite.dispose();
        // Cell aliases share one subsprite. Never dispose the source atlas.
        var released:Dictionary = new Dictionary();
        for each (var sprite:CharViewSprite in sprites) {
            if (!released[sprite.bmp]) {
                released[sprite.bmp] = true;
                sprite.bmp.dispose();
            }
        }
        this.sprites       = {};'''),
          ('loading     = false;\n\t\tif (pendingRedraw) redraw();', ''),
          ('file_total = n;\n\t\tif (pendingRedraw) redraw();',
           '''file_total = n;
        loading = false;
        if (pendingRedraw) redraw();'''),
          ('if (file_total == 0 && ss_total == 0 && !loading) {\n\t\t\treload();\n\t\t}',
           'ensureModel();'))

    # Only the currently visible parts need a recolored buffer. Resetting
    # offsets, visibility or the animation does not change the source pixels.
    patch('coc/view/CompositeLayer.as',
          ('this.dst = new BitmapData(src.width, src.height,true,0);', ''),
          ('this.dst.draw(src);', ''),
          ('currentLayer = _layer;\n\t\tdirty = true;', 'currentLayer = _layer;'),
          ('dirty = true;\n\t}\n\n\tpublic function draw():BitmapData {\n\t\tif (dirty) doUpdate();',
           '''}

    public function dispose():void {
        if (dst) dst.dispose();
    }

    public function draw():BitmapData {'''),
          ('return dst;', 'if (dirty) doUpdate();\n\t\treturn dst;'),
          ('recolor(keyColors, src, dst);',
           '''if (!dst) dst = new BitmapData(src.width, src.height, true, 0);
        recolor(keyColors, src, dst);
        dirty = false;'''))
    patch('coc/view/CompositeImage.as',
          ('import coc.view.charview.CharViewCompiler;',
           'import classes.CoC;\nimport coc.view.charview.CharViewCompiler;'),
          # In fullbodyBg/imp the three skin2 keys paint only the limbs.
          # The tome sets them to midnight black, then the normal shadows
          # darken by 8 and 25 HSL points, losing the extremities on black.
          ('part.setKeyColors(keyColors);',
           'part.setKeyColors(part.name == "fullbodyBg/imp" ? impLimbColors(keyColors) : keyColors);'),
          ('public function draw(keyColors:Object):BitmapData {',
           '''private static function impLimbColors(colors:Object):Object {
        if (!CoC.instance.mainViewManager.darkThemeImpl()) return colors;
        var tone:Object = Color.toHsl(colors[0xFF9999]);
        // Only lift tones whose deepest limb shadow would clip to black.
        if (tone.l >= 25) return colors;
        var local:Object = {};
        for (var key:String in colors) local[key] = colors[key];
        tone.l = 43;
        var base:uint = Color.fromHsl(tone);
        local[0xFF9999] = base;
        local[0xEB8D8D] = Color.darken(base, 8);
        local[0xBB7777] = Color.darken(base, 25);
        return local;
    }
    public function draw(keyColors:Object):BitmapData {'''),
          ('public function reset():void {',
           '''public function dispose():void {
        for each (var part:CompositeLayer in allParts) part.dispose();
        bmp.dispose();
    }
    public function reset():void {'''))
