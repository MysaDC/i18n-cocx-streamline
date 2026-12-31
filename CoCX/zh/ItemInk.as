package coc {
import coc.view.IconLib;
import flash.display.Bitmap;
import flash.display.BitmapData;
import flash.utils.Dictionary;

// Sample only on first use. Aliases and generic equipment icons share a bitmap.
public final class ItemInk {
    private static const colors:Dictionary = new Dictionary(true);

    public static function color(iconId:String, dark:Boolean):uint {
        var image:Bitmap = iconId ? IconLib.getBitmap(iconId) : null;
        var data:BitmapData = image ? image.bitmapData : null;
        if (!data) return dark ? 0xffd388 : 0x6b3900;
        if (!colors[data]) colors[data] = palette(data);
        return colors[data][dark ? 1 : 0];
    }

    // Pool related shades of each hue instead of counting exact RGB triples.
    // The atlas has transparent margins and black pixel-art outlines. A white
    // glint or a one-pixel coloured rim shouldn't outweigh the centre of a pill.
    private static function palette(data:BitmapData):Array {
        var bins:Array = [];
        var best:Array;
        var w:int = data.width, h:int = data.height;
        var pixels:Vector.<uint> = data.getVector(data.rect);
        for (var y:int = 1; y < h-1; ++y) {
            for (var x:int = 1; x < w-1; ++x) {
                var i:int = y*w+x;
                var pixel:uint = pixels[i];
                if ((pixel >>> 24) < 160) continue;
                var r:int = pixel >> 16 & 255, g:int = pixel >> 8 & 255, b:int = pixel & 255;
                var hi:int = Math.max(r,g,b), delta:int = hi - Math.min(r,g,b);
                if (hi < 28) continue;
                var weight:Number = 1 + delta / 96;
                var bin:int = 18; // neutral
                if (delta > 24) {
                    var hue:Number = hi == r ? (g-b)/delta :
                                     hi == g ? 2+(b-r)/delta : 4+(r-g)/delta;
                    bin = Math.round(3*hue+18) % 18;
                } else if (hi > 235) weight *= 0.3;
                if (hi < 72) weight *= 0.4;
                if (rim(pixels[i-1]) || rim(pixels[i+1]) ||
                    rim(pixels[i-w]) || rim(pixels[i+w])) weight *= 0.4;
                if (!bins[bin]) bins[bin] = [0,0,0,0];
                var group:Array = bins[bin];
                group[0] += weight;
                group[1] += weight*r;
                group[2] += weight*g;
                group[3] += weight*b;
                if (!best || group[0] > best[0]) best = group;
            }
        }
        if (!best) return [0x373737,0xcacaca];
        return [tone(best, false), tone(best, true)];
    }

    private static function rim(pixel:uint):Boolean {
        return (pixel >>> 24) < 160 || (pixel & 0xe0e0e0) == 0;
    }

    // Scale the whole colour toward black or white, preserving its hue.
    private static function tone(bin:Array, dark:Boolean):uint {
        var r:Number = bin[1]/bin[0], g:Number = bin[2]/bin[0], b:Number = bin[3]/bin[0];
        var light:Number = Math.sqrt(0.213*r*r + 0.715*g*g + 0.072*b*b);
        var scale:Number = Math.min(1, 61/light), add:Number = 0;
        if (dark) {
            scale = Math.min(1, 65/(255 - (0.213*r + 0.715*g + 0.072*b)));
            add = 255*(1-scale);
        }
        return (Math.round(r*scale+add) << 16) | (Math.round(g*scale+add) << 8) |
                Math.round(b*scale+add);
    }
}
}
