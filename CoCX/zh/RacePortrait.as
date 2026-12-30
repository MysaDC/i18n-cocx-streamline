package classes {
import classes.BodyParts.*;
import classes.Races.UnicornRace;

/**
 * Score-page looks for the v3 paper doll. Never run the race's transform
 * actions here: even a throwaway Player would share world flags and effects.
 * Only names used by the model are shadowed. Build, hairstyle, equipment,
 * display settings and stats continue to come from the actual player.
 */
public final class RacePortrait {
    private static function color(choice:*, current:String):String {
        if (choice is Array) return choice.indexOf(current) >= 0 ? current : choice[0];
        return choice || current;
    }

    public static function project(pc:Player, form:Object):Object {
        var lower:int = form.legs || LowerBody.HUMAN;
        var info:Object = LowerBody.Types[lower];
        var count:int = form.legCount || info.legCount || 2;
        var base:int = form.base || Skin.PLAIN;
        var coat:int = form.coat || Skin.PLAIN;
        var coverage:int = coat ? (form.cover || Skin.COVERAGE_HIGH) : Skin.COVERAGE_NONE;
        var pattern:int = form.pattern || Skin.PATTERN_NONE;
        var view:Object = {
            // Color sources for both palettes. Avoid inheriting an unrelated
            // second color if a species constrains the primary color.
            hairColor1: color(form.hairColor, pc.hairColor1),
            hairColor2: color(form.hair2 || form.hairColor, pc.hairColor2),
            furColor1: color(form.fur, pc.furColor1),
            furColor2: color(form.fur2 || form.fur, pc.furColor2),
            scaleColor1: color(form.scales, pc.scaleColor1),
            scaleColor2: color(form.scales2 || form.scales, pc.scaleColor2),
            chitinColor1: color(form.chitin, pc.chitinColor1),
            chitinColor2: color(form.chitin2 || form.chitin, pc.chitinColor2),
            featherColor1: color(form.feather, pc.featherColor1),
            featherColor2: color(form.feather2 || form.feather, pc.featherColor2),
            skinColor1: color(form.tone, pc.skinColor1),
            skinColor2: color(form.tone2, pc.skinColor2),
            skinColor3: pc.skinColor3,
            eyes: {type: form.eyes || Eyes.HUMAN, colour: color(form.iris, pc.eyes.colour)}
        };
        // Elementals, the hellhound collar and some headgear each replace
        // the whole doll. Exclude competing masks even on elemental forms.
        view.ElementalBodyType = form.element || 0;
        view.wholeSprite = form.wholeSprite;
        view.ears = {type: form.ears || Ears.HUMAN};
        view.faceType = form.face || Face.HUMAN;
        view.tongue = {type: form.tongue || Tongue.HUMAN};
        view.hairType = form.hair || Hair.NORMAL;
        if (form.style) view.hairStyle = form.style;
        view.horns = {type: form.horns || Horns.NONE, count: form.hornCount || (form.horns ? 2 : 0)};
        view.antennae = {type: form.antennae || Antennae.NONE};
        view.wings = {type: form.wings || Wings.NONE};
        view.arms = {type: form.arms || Arms.HUMAN};
        view.rearBody = {type: form.back || RearBody.NONE};
        view.lowerBody = lower;
        view.legCount = count;
        view.tailType = form.tail || Tail.NONE;
        view.tailCount = form.tails || (form.tail ? 1 : 0);
        view.skin = {
            type: coat || base, pattern: pattern, coverage: coverage,
            base: {type: base, pattern: pattern}, coat: {type: coat, pattern: pattern}
        };
        view.isTaur = function():Boolean {
            return count == 4 && lower != LowerBody.PLANT_FLOWER && lower != LowerBody.HYDRA;
        };
        view.isDrider = function():Boolean { return Boolean(info.isDrider); };
        view.hasFullCoatOfType = function(...types:Array):Boolean {
            return coverage >= Skin.COVERAGE_HIGH && types.indexOf(coat) >= 0;
        };
        view.hasPartialCoatOfType = function(...types:Array):Boolean {
            return coverage == Skin.COVERAGE_LOW && types.indexOf(coat) >= 0;
        };

        // Stances, cores and a temporary human disguise override entire layers.
        view.PlayerIsInHumanForm = false;
        view.PlayerIsStancing = view.PlayerIsFeralStancing = false;
        view.PlayerIsSitStancing = view.PlayerIsGargoyleStancing = false;
        view.CancerCrabStance = false;
        view.hydraTails = form.hydra || 0;
        view.SlimeCore = form.slime == true;
        view.DarkSlimeCore = form.darkSlime == true;
        view.AzazelPhylactery = form.azazel == true;
        view.AkbalFire = form.fire == true;
        view.CaveWyrmNipples = form.glow == true;
        view.CaveWyrmPussy = view.MindBreakerPussy = false;
        return view;
    }

    // Every literal is fresh; variants share only the specified common traits.
    private static function variants(shared:Object, options:Array):Array {
        for each (var option:Object in options) {
            for (var key:String in shared) if (!(key in option)) option[key] = shared[key];
        }
        return options;
    }

    private static function equines(pc:Player, winged:Boolean):Array {
        var forms:Array = variants({
            ears:Ears.HORSE, legs:LowerBody.HOOFED, taurOption:true, legCount:pc.isTaur() ? 4 : 2,
            tail:Tail.HORSE, hornCount:6, face:pc.faceType == Face.HORSE ? Face.HORSE : Face.HUMAN
        }, [
            {title:winged ? "天角兽" : "独角兽", horns:Horns.UNICORN,
                wings:winged ? Wings.FEATHERED_ALICORN : Wings.NONE, iris:"blue",
                hairColor:UnicornRace.UnicornHairColors, fur:UnicornRace.UnicornFurColors, feather:"white"},
            {title:winged ? "梦魇" : "双角兽", horns:Horns.BICORN,
                wings:winged ? Wings.NIGHTMARE : Wings.NONE, iris:"red",
                hairColor:["midnight black","silver","black","midnight"],
                fur:["midnight black","silver","black","midnight"], feather:"black"}
        ]);
        if (pc.horns.type == Horns.BICORN) forms.reverse();
        return forms;
    }

    // Choose a representative high-score form, not a tier or a predicted
    // score. Where a sprite set lacks the species, label its closest look.
    public static function formsFor(race:Race, pc:Player):Array {
        var alt:Boolean = CoC.instance.settings.charviewModel != 0;
        switch (race) {
            case Races.HUMAN:
                return [{tone:["light","tan","olive","dark","fair","pale"]}];
            case Races.CAT:
                return variants({ears:Ears.CAT, eyes:Eyes.CAT, tail:Tail.CAT, arms:Arms.CAT,
                    legs:LowerBody.CAT, coat:Skin.FUR}, [
                    {title:"猫人", face:Face.CAT_CANINES, cover:Skin.COVERAGE_LOW},
                    {title:"兽面猫人", face:Face.CAT}
                ]);
            case Races.NEKOMATA:
                return [{ears:Ears.CAT, eyes:Eyes.CAT, face:Face.CAT_CANINES, arms:Arms.CAT,
                    legs:LowerBody.CAT, tail:Tail.CAT, tails:2, back:RearBody.LION_MANE, coat:Skin.FUR}];
            case Races.CHESHIRE:
                return [{ears:Ears.CAT, eyes:Eyes.CAT, iris:"yellow", face:Face.CHESHIRE,
                    arms:Arms.CAT, legs:LowerBody.CAT, tail:Tail.CAT, coat:Skin.FUR,
                    pattern:Skin.PATTERN_TIGER_STRIPES, fur:"purple", fur2:"bright pink"}];
            case Races.HELLCAT:
                return variants({ears:Ears.CAT, eyes:Eyes.INFERNAL, face:Face.CAT_CANINES, fire:true,
                    arms:Arms.CAT, legs:LowerBody.CAT, hair:Hair.BURNING, hairColor:"orange",
                    tone:"ashen", coat:Skin.FUR, fur:"midnight black"}, [
                    {title:"地狱猫", tail:Tail.BURNING}, {title:"双尾火猫", tail:Tail.TWINKASHA}
                ]);
            case Races.DISPLACERBEAST:
                return [{ears:Ears.DISPLACER, eyes:Eyes.DISPLACER, face:Face.CAT,
                    arms:Arms.DISPLACER, legs:LowerBody.LION, tail:Tail.CAT, back:RearBody.DISPLACER_TENTACLES,
                    tone:"dark gray", coat:Skin.FUR, fur:["midnight black","black","midnight"]}];
            case Races.SPHINX:
                return [{ears:Ears.LION, eyes:Eyes.CAT, face:Face.CAT_CANINES, arms:Arms.SPHINX,
                    legs:LowerBody.CAT, legCount:4, tail:Tail.CAT, wings:Wings.FEATHERED_SPHINX,
                    coat:Skin.FUR, fur:"tawny", feather:"golden"}];
            case Races.LIZARD:
                return [{ears:Ears.LIZARD, eyes:Eyes.LIZARD, face:Face.LIZARD, arms:Arms.LIZARD,
                    legs:LowerBody.LIZARD, tail:Tail.LIZARD, coat:Skin.SCALES}];
            case Races.DRAGON:
                return variants({ears:Ears.DRAGON, eyes:Eyes.DRACONIC, arms:Arms.DRACONIC,
                    legs:LowerBody.DRAGON, tail:Tail.DRACONIC, horns:Horns.DRACONIC_X4_12_INCH_LONG,
                    coat:Skin.DRAGON_SCALES}, [
                    {title:"龙人", face:Face.DRAGON_FANGS, wings:Wings.DRACONIC_LARGE},
                    {title:"巨翼龙族", face:Face.DRAGON, wings:Wings.DRACONIC_HUGE}
                ]);
            case Races.DRAGONNE:
                return [{ears:Ears.CAT, eyes:Eyes.CAT, iris:"red", face:Face.CAT, arms:Arms.LION,
                    legs:LowerBody.LION, tail:Tail.DRACONIC, horns:Horns.DRACONIC_X4_12_INCH_LONG,
                    back:RearBody.LION_MANE, wings:Wings.DRACONIC_LARGE, coat:Skin.DRAGON_SCALES,
                    scales:"golden", fur:"tawny"}];
            case Races.RACCOON:
                return [{ears:Ears.RACCOON, face:Face.RACCOON_MASK, iris:"golden", arms:Arms.RACCOON,
                    legs:LowerBody.RACCOON, tail:Tail.RACCOON, coat:Skin.FUR, fur:["brown","chocolate","tan","caramel"]}];
            case Races.DOG:
                return [{ears:Ears.DOG, face:Face.DOG, arms:Arms.CANINE, legs:LowerBody.DOG,
                    tail:Tail.DOG, coat:Skin.FUR}];
            case Races.WOLF:
            case Races.WEREWOLF:
                return variants({ears:Ears.WOLF, arms:Arms.WOLF, legs:LowerBody.WOLF, tail:Tail.WOLF,
                    face:race == Races.WOLF ? Face.WOLF : Face.WOLF_FANGS, coat:Skin.FUR}, [
                    {title:race == Races.WOLF ? "狼" : "狼人", eyes:Eyes.FERAL,
                        back:race == Races.WOLF ? RearBody.NONE : RearBody.WOLF_COLLAR},
                    {title:"芬里尔", eyes:Eyes.FENRIR, iris:"glacial blue", back:RearBody.FENRIR_ICE_SPIKES,
                        fur:"glacial white", hairColor:"glacial white"}
                ]);
            case Races.FOX:
                return [{ears:Ears.FOX, eyes:Eyes.FOX, face:Face.FOX, arms:Arms.FOX, legs:LowerBody.FOX,
                    tail:Tail.FOX, coat:Skin.FUR, fur:["reddish-orange","white","brown","tan"], fur2:"white"}];
            case Races.FERRET:
                return [{ears:Ears.FERRET, eyes:Eyes.WEASEL, iris:"golden", face:Face.FERRET_MASK,
                    legs:LowerBody.FERRET, tail:Tail.FERRET, coat:Skin.FUR}];
            case Races.KITSUNE:
                return variants({ears:Ears.FOX, eyes:Eyes.FOX, tail:Tail.FOX, arms:Arms.KITSUNE,
                    pattern:Skin.PATTERN_MAGICAL_TATTOO, fur2:"white"}, [
                    {title:"双尾妖狐", tails:2, fur:["reddish-orange","black","red","white"]},
                    {title:"九尾妖狐", tails:9, hairColor:["metallic golden","golden","white","silver"],
                        fur:"golden", legs:LowerBody.FOX, coat:Skin.FUR, cover:Skin.COVERAGE_LOW}
                ]);
            case Races.KITSHOO:
                return [{ears:Ears.FOX, eyes:Eyes.FOX, face:Face.SALAMANDER_FANGS, arms:Arms.SALAMANDER,
                    legs:LowerBody.SALAMANDER, tail:Tail.KITSHOO, tails:3, pattern:Skin.PATTERN_MAGICAL_TATTOO,
                    fur:"reddish-orange", scales:"blazing red"}];
            case Races.HORSE:
                return [{ears:Ears.HORSE, face:Face.HORSE, legs:LowerBody.HOOFED, tail:Tail.HORSE, coat:Skin.FUR,
                    taurOption:true, legCount:pc.isTaur() ? 4 : 2}];
            case Races.UNICORN:
            case Races.ALICORN:
                return equines(pc, race == Races.ALICORN);
            case Races.CENTAUR:
                return [{ears:Ears.HORSE, legs:LowerBody.HOOFED, legCount:4, tail:Tail.HORSE}];
            case Races.MINOTAUR:
                return [{ears:Ears.COW, horns:Horns.COW_MINOTAUR, face:Face.COW_MINOTAUR, legs:LowerBody.CLOVEN_HOOFED,
                    tail:Tail.COW, coat:Skin.FUR, fur:["brown","chocolate","black"]}];
            case Races.COW:
                return [{ears:Ears.COW, horns:Horns.COW_MINOTAUR, hair:Hair.COW, legs:LowerBody.CLOVEN_HOOFED,
                    tail:Tail.COW, fur:"white", fur2:"black"}];
            case Races.SANDTRAP:
                return [{eyes:Eyes.BLACK_EYES_SAND_TRAP, wings:Wings.GIANT_DRAGONFLY, tone:"sandy brown"}];
            case Races.BEE:
                return [{antennae:Antennae.BEE, eyes:Eyes.BLACK_EYES_SAND_TRAP, wings:Wings.BEE_LARGE, arms:Arms.BEE,
                    legs:LowerBody.BEE, tail:Tail.BEE_ABDOMEN, coat:Skin.CHITIN, cover:Skin.COVERAGE_LOW,
                    pattern:Skin.PATTERN_BEE_STRIPES, chitin:"yellow", chitin2:"black"}];
            case Races.GOBLIN:
                return [{ears:Ears.BIG, face:Face.ANIMAL_TOOTHS, tone:["green","pale yellow","grayish-blue","dark green","emerald"],
                    iris:["yellow","red","purple"], hairColor:["red","purple","green","blue","pink","orange"]}];
            case Races.DEMON:
                return variants({ears:Ears.ELFIN, eyes:Eyes.DEMON, face:Face.DEMON, tail:Tail.DEMONIC,
                    arms:alt ? Arms.DEVIL : Arms.DEMON, approx:alt, wings:Wings.BAT_LIKE_LARGE}, [
                    {title:"魔爪恶魔", horns:Horns.DEMON, legs:LowerBody.DEMONIC_CLAWS},
                    {title:"蹄足恶魔", horns:Horns.GOAT, legs:LowerBody.DEMONIC_CLOVEN_HOOFS}
                ]);
            case Races.DEVIL:
                return [{ears:Ears.GOAT, eyes:Eyes.DEVIL, face:Face.DEVIL_FANGS, horns:Horns.GOATQUAD,
                    arms:Arms.DEVIL, legs:LowerBody.CLOVEN_HOOFED, tail:Tail.DEMONIC, wings:Wings.DEVILFEATHER}];
            case Races.SHARK:
                return variants({ears:Ears.SHARK, arms:Arms.SHARK, coat:Skin.AQUA_SCALES,
                    scales:["gray","rough gray","dark gray","iridescent gray","ashen grayish-blue"]}, [
                    {title:"鲨人", face:Face.SHARK_TEETH, back:RearBody.SHARK_FIN, legs:LowerBody.SHARK, tail:Tail.SHARK},
                    {title:"深渊鲨", face:Face.ABYSSAL_SHARK, back:RearBody.ABYSSAL_SHARK_FIN,
                        legs:LowerBody.ABYSSAL_SHARK, tail:Tail.ABYSSAL_SHARK, scales:"abyssal black"}
                ]);
            case Races.ORCA:
                return [{ears:Ears.ORCA, iris:"orange", face:Face.ORCA, arms:Arms.ORCA, legs:LowerBody.ORCA,
                    tail:Tail.ORCA, base:Skin.AQUA_RUBBER_LIKE, pattern:Skin.PATTERN_ORCA_UNDERBODY,
                    tone:"black", tone2:"white"}];
            case Races.OOMUKADE:
                return [{ears:Ears.ELFIN, eyes:Eyes.CENTIPEDE, face:Face.ANIMAL_TOOTHS, antennae:Antennae.CENTIPEDE,
                    arms:Arms.CENTIPEDE, legs:LowerBody.CENTIPEDE, back:RearBody.CENTIPEDE,
                    pattern:Skin.PATTERN_VENOMOUS_MARKINGS, chitin:"black", chitin2:"red"}];
            case Races.ONI:
                return variants({ears:Ears.ONI, eyes:Eyes.ONI, face:Face.ONI_TEETH, arms:Arms.ONI,
                    pattern:Skin.PATTERN_BATTLE_TATTOO, iris:["red","orange","yellow","green"]}, [
                    {title:"独角鬼", horns:Horns.ONI, hornCount:1}, {title:"双角鬼", horns:Horns.ONI_X2}
                ]);
            case Races.ELF:
            case Races.WOODELF:
            case Races.DARK_ELF:
                var elf:Object = {ears:Ears.ELVEN, eyes:Eyes.ELF, face:Face.ELF, arms:Arms.ELF, legs:LowerBody.ELF};
                if (race == Races.WOODELF) {
                    elf.tone = "light";
                    elf.hairColor = "golden blonde";
                    elf.iris = "light green";
                } else if (race == Races.DARK_ELF) {
                    elf.tone = ["ebony","dark","black","dark purple","gray"];
                    elf.hairColor = ["white","silver","golden blonde"];
                    elf.iris = ["red","pink","silver","light blue"];
                }
                return [elf];
            case Races.ORC:
                return [{approx:true, ears:Ears.ELFIN, face:Face.ONI_TEETH, pattern:Skin.PATTERN_BATTLE_TATTOO,
                    tone:["green","gray","brown","red"]}];
            case Races.RAIJU:
                return [{ears:Ears.RAIJU, eyes:Eyes.RAIJU, iris:["turquoise","blue","green","light green"],
                    face:Face.WEASEL, arms:Arms.RAIJU_PAWS, legs:LowerBody.RAIJU, tail:Tail.RAIJU,
                    hair:Hair.STORM, wings:Wings.THUNDEROUS_AURA, back:RearBody.RAIJU_MANE,
                    pattern:Skin.PATTERN_LIGHTNING_SHAPED_TATTOO}];
            case Races.THUNDERBIRD:
                return [{ears:Ears.ELFIN, eyes:Eyes.RAIJU, hair:Hair.STORM, wings:Wings.FEATHERED_LARGE,
                    arms:Arms.HARPY, legs:LowerBody.HARPY, tail:Tail.THUNDERBIRD, back:RearBody.RAIJU_MANE,
                    pattern:Skin.PATTERN_LIGHTNING_SHAPED_TATTOO, feather:"yellow", feather2:"light blue"}];
            case Races.BUNNY:
            case Races.EASTERBUNNY:
            case Races.LAQUINE:
                var bunny:Object = {face:Face.BUNNY, ears:Ears.BUNNY, legs:LowerBody.BUNNY,
                    tail:race == Races.LAQUINE ? Tail.HORSE : Tail.RABBIT, coat:Skin.FUR};
                if (race == Races.EASTERBUNNY) {
                    bunny.fur = "white";
                    bunny.fur2 = "pink";
                    bunny.ears = alt ? Ears.BUNNY : Ears.BUNNY_2;
                }
                return [bunny];
            case Races.HARPY:
                return [{hair:Hair.FEATHER, wings:Wings.FEATHERED_LARGE, tail:Tail.HARPY,
                    arms:Arms.HARPY, legs:LowerBody.HARPY}];
            case Races.SPIDER:
                return variants({ears:Ears.ELFIN, eyes:Eyes.SPIDER, face:Face.SPIDER_FANGS,
                    arms:Arms.SPIDER, coat:Skin.CHITIN}, [
                    {title:"蜘蛛人", legs:LowerBody.CHITINOUS_SPIDER_LEGS, tail:Tail.SPIDER_ADBOMEN},
                    {title:"蛛身人", legs:LowerBody.DRIDER}
                ]);
            case Races.KANGAROO:
                return [{ears:Ears.KANGAROO, face:Face.KANGAROO, legs:LowerBody.KANGAROO, tail:Tail.KANGAROO,
                    coat:Skin.FUR, fur:"tawny", fur2:"white"}];
            case Races.MOUSE:
                return variants({ears:Ears.MOUSE, coat:Skin.FUR}, [
                    {title:"小鼠", face:Face.MOUSE, legs:LowerBody.MOUSE, tail:Tail.MOUSE},
                    {title:"火鼠", face:Face.BUCKTEETH, legs:LowerBody.HINEZUMI, tail:Tail.HINEZUMI,
                        arms:Arms.HINEZUMI, hair:Hair.BURNING, hairColor:"red"}
                ]);
            case Races.MANTIS:
                return [{antennae:Antennae.MANTIS, arms:Arms.MANTIS, legs:LowerBody.MANTIS,
                    tail:Tail.MANTIS_ABDOMEN, wings:Wings.MANTIS_LARGE, coat:Skin.CHITIN,
                    chitin:["green","emerald","turquoise"]}];
            case Races.SALAMANDER:
                return [{ears:Ears.LIZARD, eyes:Eyes.LIZARD, face:Face.SALAMANDER_FANGS, arms:Arms.SALAMANDER,
                    legs:LowerBody.SALAMANDER, tail:Tail.SALAMANDER, coat:Skin.SCALES,
                    scales:["blazing red","red","orange","reddish-orange"]}];
            case Races.CAVEWYRM:
                return [{ears:Ears.CAVE_WYRM, eyes:Eyes.CAVE_WYRM, tongue:Tongue.CAVE_WYRM, face:Face.SALAMANDER_FANGS,
                    arms:Arms.CAVE_WYRM, legs:LowerBody.CAVE_WYRM, tail:Tail.CAVE_WYRM, coat:Skin.SCALES,
                    tone:"grayish-blue", scales:"grayish-blue", iris:"neon blue", glow:true}];
            case Races.NAGA:
            case Races.GORGON:
            case Races.VOUIVRE:
            case Races.COUATL:
            case Races.HYDRA:
            case Races.APOPHIS:
            case Races.MARILITH:
                return [serpent(race, alt)];
            case Races.FIRESNAILS:
                return [{antennae:Antennae.FIRE_SNAIL, face:Face.FIRE_SNAIL, legs:LowerBody.FIRE_SNAIL,
                    back:RearBody.SNAIL_SHELL, hair:Hair.BURNING, tone:["orange","red"], iris:["yellow","orange","red"]}];
            case Races.PHOENIX:
                return [{hair:Hair.FEATHER, eyes:Eyes.LIZARD, wings:Wings.FEATHERED_PHOENIX,
                    arms:Arms.PHOENIX, legs:LowerBody.HARPY, tail:Tail.SALAMANDER,
                    feather:"red", feather2:"golden", scales:"blazing red"}];
            case Races.SCYLLA:
                return variants({ears:Ears.ELFIN, iris:["purple","light purple","bright pink"],
                    tone:"ghostly pale", base:Skin.AQUA_RUBBER_LIKE}, [
                    {title:"斯库拉", legs:LowerBody.SCYLLA},
                    {title:"克拉肯", eyes:Eyes.KRAKEN, horns:Horns.KRAKEN, arms:Arms.KRAKEN, legs:LowerBody.KRAKEN}
                ]);
            case Races.PLANT:
                return [{ears:Ears.ELFIN, horns:Horns.ORCHID, arms:Arms.PLANT2, legs:LowerBody.PLANT_HIGH_HEELS,
                    hairColor:["leaf green","green","dark green"], tone:"light green"}];
            case Races.ALRAUNE:
                return variants({ears:Ears.ELFIN, arms:Arms.PLANT, hairColor:"leaf green", tone2:"pink"}, [
                    {title:"曼陀罗花妖", legs:LowerBody.PLANT_FLOWER},
                    {title:"双生花妖", legs:LowerBody.FLOWER_LILIRAUNE}
                ]);
            case Races.YGGDRASIL:
                return [{approx:true, face:Face.DRAGON_FANGS, ears:Ears.LIZARD, horns:Horns.ANTLERS,
                    arms:Arms.PLANT2, legs:LowerBody.FEY_DRAGON, tail:Tail.YGGDRASIL, wings:Wings.FEY_DRAGON,
                    tone:["mahogany","brown","black"], hairColor:"green", scales:"leaf green", iris:"green"}];
            case Races.PIG:
                return variants({ears:Ears.PIG, tail:Tail.PIG, legs:LowerBody.CLOVEN_HOOFED}, [
                    {title:"猪人", face:Face.PIG, tone:["pink","tan","sable"]},
                    {title:"野猪人", face:Face.BOAR, coat:Skin.FUR, fur:["brown","black","red","gray"]}
                ]);
            case Races.SATYR:
                return [{ears:Ears.ELFIN, eyes:Eyes.GOAT, iris:"golden", horns:Horns.GOAT, arms:Arms.SATYR,
                    legs:LowerBody.CLOVEN_HOOFED, tail:Tail.GOAT, fur:["auburn","mahogany","brown","red"]}];
            case Races.RHINO:
                return [{approx:true, ears:Ears.RHINO, face:Face.RHINO, legs:LowerBody.HOOFED, tail:Tail.RHINO, tone:"gray"}];
            case Races.DEER:
                return [{ears:Ears.DEER, face:Face.DEER, horns:Horns.ANTLERS, legs:LowerBody.CLOVEN_HOOFED,
                    tail:Tail.DEER, coat:Skin.FUR, fur:["brown","white","silver-white"]}];
            case Races.MANTICORE:
                return [{ears:Ears.LION, eyes:Eyes.MANTICORE, face:Face.MANTICORE, back:RearBody.LION_MANE,
                    arms:Arms.LION, legs:LowerBody.LION, tail:Tail.MANTICORE_PUSSYTAIL, wings:Wings.MANTICORE_LARGE}];
            case Races.REDPANDA:
                return [{ears:Ears.RED_PANDA, face:Face.RACCOON_MASK, arms:Arms.RED_PANDA, legs:LowerBody.RED_PANDA,
                    tail:Tail.RED_PANDA, coat:Skin.FUR, fur:"auburn", fur2:"white", approx:true}];
            case Races.BEARANDPANDA:
                return variants({arms:Arms.BEAR, legs:LowerBody.BEAR, tail:Tail.BEAR, coat:Skin.FUR}, [
                    {title:"熊", ears:Ears.BEAR, face:Face.ANIMAL_TOOTHS, fur:["brown","black","white"], approx:true},
                    {title:"熊猫", ears:Ears.PANDA, face:Face.PANDA, fur:"white", fur2:"black"}
                ]);
            case Races.SIREN:
                return [{ears:Ears.SHARK, face:Face.SHARK_TEETH, hair:Hair.FEATHER, arms:Arms.HARPY,
                    legs:LowerBody.SHARK, wings:Wings.FEATHERED_LARGE, tail:Tail.SHARK,
                    hairColor:"silver", coat:Skin.AQUA_SCALES, scales:"grayish-blue", feather:"silver"}];
            case Races.YETI:
                return [{ears:Ears.YETI, face:Face.YETI_FANGS, arms:Arms.YETI, legs:LowerBody.YETI, hair:Hair.FLUFFY,
                    back:RearBody.YETI_FUR, coat:Skin.FUR, fur:"white", hairColor:"white", iris:["silver","gray"]}];
            case Races.YUKIONNA:
                return [{approx:true, style:Hair.SNOWLILY, hairColor:["silver-white","snow white","platinum blonde","quartz white"],
                    tone:["glacial white","light blue","snow white"], iris:"light purple", back:RearBody.GHOSTLY_AURA}];
            case Races.BAT:
                return [{ears:Ears.BAT, eyes:Eyes.VAMPIRE, face:Face.VAMPIRE, back:RearBody.BAT_COLLAR}];
            case Races.VAMPIRE:
            case Races.DRACULA:
                var vamp:Object = {ears:Ears.VAMPIRE, eyes:Eyes.VAMPIRE, iris:"blood-red",
                    face:Face.VAMPIRE, wings:Wings.VAMPIRE, tone:"pale"};
                if (race == Races.DRACULA) {
                    vamp.horns = Horns.DEMON;
                    vamp.tail = Tail.DEMONIC;
                    vamp.legs = LowerBody.DEMONIC_HIGH_HEELS;
                    vamp.arms = alt ? Arms.DEVIL : Arms.DEMON;
                    vamp.approx = alt;
                }
                return [vamp];
            case Races.JABBERWOCKY:
                return [{ears:Ears.BUNNY, eyes:Eyes.DRACONIC, face:Face.JABBERWOCKY, antennae:Antennae.JABBERWOCKY,
                    horns:Horns.JABBERWOCKY, wings:Wings.JABBERWOCKY, arms:Arms.JABBERWOCKY, legs:LowerBody.JABBERWOCKY,
                    tail:Tail.DRACONIC, coat:Skin.DRAGON_SCALES, scales:["magenta","pink"],
                    iris:"red", hairColor:"purplish-pink", tone:"caramel"}];
            case Races.AVIAN:
            case Races.GRYPHON:
            case Races.PEACOCK:
                var bird:Object = {approx:true, hair:Hair.FEATHER, wings:Wings.FEATHERED_AVIAN,
                    arms:Arms.HARPY, legs:LowerBody.HARPY, tail:Tail.HARPY};
                if (race == Races.GRYPHON) {
                    bird.ears = Ears.LION;
                    bird.back = RearBody.LION_MANE;
                    bird.legs = LowerBody.LION;
                    bird.fur = "golden";
                } else if (race == Races.PEACOCK) {
                    bird.feather = "turquoise";
                    bird.feather2 = "emerald";
                    bird.hairColor = "blue";
                    bird.tail = Tail.THUNDERBIRD;
                }
                return [bird];
            case Races.GARGOYLE:
                return variants({ears:Ears.ELFIN, horns:Horns.GARGOYLE, face:Face.DEVIL_FANGS,
                    tone:["gray","light gray","quartz white","dark gray","black","caramel"],
                    hairColor:["dark gray","gray","light gray","quartz white","black","caramel"]}, [
                    {title:"石翼石像鬼", arms:Arms.GARGOYLE, legs:LowerBody.GARGOYLE, tail:Tail.GARGOYLE,
                        wings:Wings.GARGOYLE_LIKE_LARGE},
                    {title:"羽翼石像鬼", arms:Arms.GARGOYLE_2, legs:LowerBody.GARGOYLE_2, tail:Tail.GARGOYLE_2,
                        wings:Wings.FEATHERED_LARGE, feather:"light gray"}
                ]);
            case Races.SLIME:
                return [{base:Skin.GOO, hair:Hair.GOO, legs:LowerBody.GOO, slime:true,
                    tone:["cerulean","green","magenta","blue","emerald","pink","milky white"]}];
            case Races.MAGMASLIME:
                return [{base:Skin.GOO, hair:Hair.GOO, legs:LowerBody.GOO, slime:true,
                    tone:["reddish-orange","red","orange"], hairColor:"blazing red", tone2:"golden"}];
            case Races.DARKSLIME:
                return [{base:Skin.GOO, hair:Hair.GOO, legs:LowerBody.GOO, darkSlime:true, eyes:Eyes.FIENDISH,
                    tone:["indigo","light purple","purple","purplish black","dark purple"], hairColor:"dark purple"}];
            case Races.JIANGSHI:
                return [{horns:Horns.SPELL_TAG, tone:["ghostly pale","light blue","snow white"]}];
            case Races.POLTERGEIST:
                return [{face:Face.GHOST, tongue:Tongue.GHOST, horns:Horns.GHOSTLY_WISPS, arms:Arms.GHOST,
                    legs:LowerBody.GHOST_2, wings:Wings.ETHEREAL, back:RearBody.GHOSTLY_AURA, tone:["white","sable"]}];
            case Races.BANSHEE:
                return [{ears:Ears.ELVEN, face:Face.ELF, eyes:Eyes.ELF, arms:Arms.GHOST, legs:LowerBody.GHOST_2,
                    back:RearBody.GHOSTLY_AURA, hairColor:["midnight black","black","snow white"],
                    iris:"light blue", tone:"pale white"}];
            case Races.MELKIE:
                return [{ears:Ears.MELKIE, face:Face.ANIMAL_TOOTHS, arms:Arms.MELKIE, legs:LowerBody.MELKIE,
                    coat:Skin.FUR, fur:["silver","gray","white","glacial white","light gray"], iris:"blue"}];
            case Races.FROSTWYRM:
                return [{ears:Ears.DRAGON, eyes:Eyes.FROSTWYRM, face:Face.ANIMAL_TOOTHS, horns:Horns.FROSTWYRM,
                    arms:Arms.FROSTWYRM, legs:LowerBody.FROSTWYRM, back:RearBody.FROSTWYRM,
                    coat:Skin.DRAGON_SCALES, scales:"glacial blue", hairColor:["glacial white","snow white","white","silver"]}];
            case Races.CANCER:
                return [{arms:Arms.CANCER, legs:LowerBody.CANCER, iris:"orange", chitin:"red"}];
            case Races.USHIONNA:
                return [{approx:true, ears:Ears.COW, eyes:Eyes.SPIDER, horns:Horns.COW_MINOTAUR,
                    arms:Arms.SPIDER, legs:LowerBody.DRIDER, tail:Tail.COW, tone:["purple","red","green","gray","pale"]}];
            case Races.FAIRY:
                return [{ears:Ears.ELVEN, face:Face.FAIRY, arms:Arms.ELF, legs:LowerBody.ELF, wings:Wings.FAIRY}];
            case Races.GREMLIN:
                return [{ears:Ears.GREMLIN, eyes:Eyes.GREMLIN, face:Face.CRAZY, hair:Hair.CRAZY,
                    hairColor:["emerald","green","dark green","aqua","light green","olive","lime green","turquoise"],
                    iris:["yellow","red","purple"]}];
            case Races.KAMAITACHI:
                return [{ears:Ears.WEASEL, eyes:Eyes.WEASEL, face:Face.WEASEL, arms:Arms.KAMAITACHI,
                    legs:LowerBody.WEASEL, tail:Tail.WEASEL, wings:Wings.WINDY_AURA, coat:Skin.FUR,
                    pattern:Skin.PATTERN_SCAR_WINDSWEPT, iris:"golden"}];
            case Races.GAZER:
                return [{eyes:Eyes.MONOEYE, iris:"red", face:Face.ANIMAL_TOOTHS, arms:Arms.GAZER,
                    legs:LowerBody.GAZER, back:RearBody.TENTACLE_EYESTALKS, pattern:Skin.PATTERN_OIL,
                    tone:["snow white","red","pale white"], hairColor:["black","midnight","midnight black"]}];
            case Races.RATATOSKR:
                return [{ears:Ears.SQUIRREL, eyes:Eyes.RATATOSKR, face:Face.SMUG, hair:Hair.RATATOSKR,
                    arms:Arms.SQUIRREL, legs:LowerBody.SQUIRREL, tail:Tail.SQUIRREL, coat:Skin.FUR,
                    hairColor:["caramel","brown","chocolate","russet"]}];
            case Races.WENDIGO:
                return [{ears:Ears.DEER, face:Face.DEER, horns:Horns.ANTLERS, back:RearBody.FUR_COAT,
                    arms:Arms.WENDIGO, legs:LowerBody.WENDIGO, tail:Tail.WENDIGO,
                    iris:"spectral blue", hairColor:"silver-white", fur:"glacial white"}];
            case Races.TROLL:
            case Races.GLACIAL_TROLL:
                return [{approx:true, face:Face.TROLL, ears:Ears.ELFIN, tail:Tail.TROLL,
                    coat:Skin.FUR, fur:race == Races.TROLL ? ["green","gray"] : ["blue","white"],
                    tone:race == Races.TROLL ? "green" : "glacial blue"}];
            case Races.ATLACH_NACHA:
                return [{ears:Ears.ELFIN, eyes:Eyes.SPIDER, face:Face.SPIDER_FANGS, arms:Arms.SPIDER,
                    legs:LowerBody.ATLACH_NACHA, back:RearBody.ATLACH_NACHA, coat:Skin.CHITIN,
                    hairColor:"midnight purple", chitin:"midnight purple"}];
            case Races.SEA_DRAGON:
                return [{ears:Ears.ORCA, eyes:Eyes.DRACONIC, face:Face.ORCA, horns:Horns.SEA_DRAGON,
                    antennae:Antennae.SEA_DRAGON, hair:Hair.PRISMATIC, tail:Tail.ORCA, wings:Wings.SEA_DRAGON,
                    arms:Arms.SEA_DRAGON, legs:LowerBody.SEA_DRAGON, pattern:Skin.PATTERN_SEA_DRAGON_UNDERBODY,
                    tone:"cerulean", tone2:"white", iris:["orange","yellow","light green"]}];
            case Races.FMINDBREAKER:
                return [{hair:Hair.MINDBREAKER, tongue:Tongue.MINDBREAKER, arms:Arms.MINDBREAKER,
                    legs:LowerBody.MINDBREAKER, back:RearBody.MINDBREAKER,
                    iris:["yellow","orange","light green"], tone:"light purple"}];
            case Races.MMINDBREAKER:
                return [{hair:Hair.MINDBREAKERMALE, eyes:Eyes.MINDBREAKERMALE, tongue:Tongue.MINDBREAKERMALE,
                    arms:Arms.MINDBREAKER, legs:LowerBody.MINDBREAKER, back:RearBody.MINDBREAKER,
                    iris:["yellow","orange","light green"], tone:"eldritch purple", approx:true}];
            case Races.ELEMENTALFUSION:
                return [{title:"风元素", element:1}, {title:"土元素", element:2},
                    {title:"火元素", element:3}, {title:"水元素", element:4}];
            case Races.ANGEL:
                return [{wings:Wings.FEATHERED_LARGE, feather:"pure white", feather2:"golden", approx:true}];
            case Races.CYCLOP:
                return [{eyes:Eyes.MONOEYE, face:Face.ANIMAL_TOOTHS}];
            case Races.ANT:
                return [{approx:true, antennae:Antennae.BEE, arms:Arms.BEE, legs:LowerBody.CHITINOUS_SPIDER_LEGS,
                    wings:Wings.BEE_SMALL, coat:Skin.CHITIN, chitin:["brown","black"]}];
            case Races.KIRIN:
                return [{ears:Ears.KIRIN, eyes:Eyes.DRACONIC, horns:Horns.KIRIN, hair:Hair.STORM, arms:Arms.LIZARD,
                    legs:LowerBody.KIRIN, tail:Tail.KIRIN, back:RearBody.RAIJU_MANE, wings:Wings.THUNDEROUS_AURA,
                    pattern:Skin.PATTERN_LIGHTNING_SHAPED_TATTOO, coat:Skin.DRAGON_SCALES, cover:Skin.COVERAGE_LOW,
                    scales:["light blue","silver","silver-white","metallic golden"], iris:["turquoise","red","light blue"],
                    hairColor:["silver","silver-white","white","snow white","golden blonde"]}];
            case Races.FAERIEDRAGON:
                return [{ears:Ears.DRAGON, eyes:Eyes.DRACONIC, face:Face.DRAGON_FANGS, wings:Wings.FEY_DRAGON,
                    arms:Arms.DRACONIC, legs:LowerBody.FEY_DRAGON, horns:Horns.DRACONIC_X4_12_INCH_LONG,
                    tail:Tail.DRACONIC, coat:Skin.DRAGON_SCALES, hairColor:"pink", scales:"purplish-pink", approx:true}];
            case Races.AZAZEL:
                return [{ears:Ears.GOAT, eyes:Eyes.GOAT, face:Face.INNOCENT, horns:Horns.GOATQUAD,
                    wings:Wings.PUREDEVILFEATHER, arms:Arms.DEVIL, legs:LowerBody.HOOFED, tail:Tail.AZAZEL,
                    iris:["pure blue","golden"], azazel:true}];
            case Races.CERBERUS:
                return variants({ears:Ears.DOG, eyes:Eyes.INFERNAL, face:Face.DOG, arms:Arms.CANINE,
                    legs:LowerBody.DOG, tail:Tail.DOG, back:RearBody.HELLHOUND_COLLAR,
                    coat:Skin.FUR, fur:"midnight black"}, [
                    {title:"地狱犬", iris:"red"}, {title:"绿焰地狱犬", iris:"green", fire:true}
                ]);
            case Races.IMP:
                return [{ears:Ears.BIG, face:Face.ANIMAL_TOOTHS, horns:Horns.ARCH_IMP, wings:Wings.BAT_LIKE_TINY,
                    tail:Tail.DEMONIC, tone:["red","orange","pale purple","royal purple","light purple"]}];
            case Races.SANDWORM:
                return [{legs:LowerBody.SANDWORM, tone:"light pink", hairColor:"pink", iris:"red"}];
            case Races.RAISUNE:
                return [{ears:Ears.FOX, eyes:Eyes.FOX, arms:Arms.RAIJU_PAWS, legs:LowerBody.RAIJU,
                    hair:Hair.STORM, wings:Wings.THUNDEROUS_AURA, back:RearBody.RAIJU_MANE,
                    tail:Tail.FOX, tails:9, pattern:Skin.PATTERN_MAGICAL_TATTOO, fur:"golden"}];
            case Races.WEREFOX:
                return [{ears:Ears.FENNEC_FOX, eyes:Eyes.FERAL, face:Face.FOX_FANGS, arms:Arms.FOX,
                    legs:LowerBody.FOX, tail:Tail.FOX, coat:Skin.FUR, back:RearBody.WOLF_COLLAR}];
            case Races.ANUBIS:
                return [{ears:Ears.JACKAL, face:Face.DOG, arms:Arms.CANINE, legs:LowerBody.DOG, tail:Tail.DOG,
                    pattern:Skin.PATTERN_GLYPH_TATTOO, iris:["red","green"], fur:["black","brown","bluish black"],
                    tone:["dark","tan","olive"]}];
            case Races.WERESPIDER:
                return [{approx:true, eyes:Eyes.SPIDER, face:Face.SPIDER_FANGS, arms:Arms.SPIDER,
                    legs:LowerBody.CHITINOUS_SPIDER_LEGS, tail:Tail.SPIDER_ADBOMEN}];
            case Races.WERESHARK:
                return [{ears:Ears.SHARK, eyes:Eyes.FERAL, face:Face.SHARK_TEETH, arms:Arms.SHARK,
                    legs:LowerBody.WERESHARK, back:RearBody.SHARK_FIN, coat:Skin.AQUA_SCALES,
                    scales:["rough gray","dark gray","iridescent gray","ashen grayish-blue","gray"]}];
            case Races.ARIGEAN:
                return variants({ears:Ears.ELVEN, arms:Arms.ARMORED_FOREARMS, legs:LowerBody.ARMORED_LEGS,
                    tone:"albino", hairColor:["white","silver"]}, [
                    {title:"绿尾", tail:Tail.ARIGEAN_GREEN},
                    {title:"红尾", tail:Tail.ARIGEAN_RED, back:RearBody.ARIGEAN_RED_AURA},
                    {title:"黄尾", tail:Tail.ARIGEAN_YELLOW, back:RearBody.ARIGEAN_YELLOW_AURA}
                ]);
            case Races.MOTH:
                return [{approx:true, antennae:Antennae.BEE, arms:Arms.BEE, legs:LowerBody.BEE,
                    wings:Wings.FAIRY, back:RearBody.FUR_COAT, chitin:["white","brown","black"],
                    iris:["red","blue"], hairColor:["blonde","white"]}];
            case Races.MUMMY:
                // The original model includes both cells but has no switch
                // case for them. Follow the Jiangshi silhouette convention.
                if (!alt) return [{tone:["tan","olive","dark"], iris:"red",
                    wholeSprite:pc.breastRows[0].breastRating > 0 ? "fullbody/femaleMummy" : "fullbody/maleMummy"}];
                return [{approx:true, tone:["tan","olive","dark"], iris:"red", hairColor:"sandy blonde",
                    pattern:Skin.PATTERN_GLYPH_TATTOO}];
            case Races.LICH:
                return [{approx:true, face:Face.DEMON, back:RearBody.GHOSTLY_AURA, iris:"light blue",
                    tone:["ghostly pale","light blue","snow white"], hairColor:["silver-white","silver","snow white"]}];
            case Races.MYCONID:
                return [{approx:alt, horns:alt ? Horns.ORCHID : Horns.SHROOM_HEADCAP, hornCount:10,
                    arms:alt ? Arms.PLANT : Arms.SHROOM_ARMS, legs:alt ? LowerBody.PLANT_FLOWER : LowerBody.SHROOM_SKIRT,
                    back:alt ? RearBody.NONE : RearBody.BRA_AND_NECK, glow:true,
                    tone:["ghostly pale","light"], hairColor:"silver-white"}];
            case Races.AUTOMATA:
                return variants({approx:alt, horns:alt ? Horns.NONE : Horns.HEADSET, arms:Arms.ARMORED_FOREARMS,
                    legs:LowerBody.ARMORED_LEGS, wings:alt ? Wings.NONE : Wings.JET_THRUSTERS,
                    tone:["pale white","metallic silver"], iris:"neon blue", hairColor:"neon blue"}, [
                    {title:"狐耳人偶", ears:alt ? Ears.FOX : Ears.AUTOMATA_FOX},
                    {title:"猫耳人偶", ears:alt ? Ears.CAT : Ears.AUTOMATA_CAT},
                    {title:"兔耳人偶", ears:alt ? Ears.BUNNY : Ears.AUTOMATA_BUNNY}
                ]);
            case Races.BAROMETZ:
                return [{approx:alt, horns:alt ? Horns.GOAT : Horns.VERDANT_RAM,
                    ears:alt ? Ears.GOAT : Ears.BAROMETZ, eyes:Eyes.GOAT, arms:Arms.PLANT,
                    legs:LowerBody.BAROMETZ, tail:alt ? Tail.GOAT : Tail.BAROMETZ, hairColor:"leaf green"}];
            case Races.HOLLOW:
                return [{approx:true, horns:Horns.DEMON, eyes:Eyes.FIENDISH, face:Face.DEMON, arms:Arms.DEVIL,
                    legs:LowerBody.KIRIN, tail:Tail.DRACONIC, tone:"white", tone2:"black", iris:"black"}];
            case Races.KRAMPUS:
                return [{approx:true, ears:Ears.GOAT, eyes:Eyes.GOAT, face:Face.DEVIL_FANGS, horns:Horns.GOATQUAD,
                    arms:Arms.FROSTWYRM, legs:LowerBody.CLOVEN_HOOFED, tail:Tail.DRACONIC, wings:Wings.DRACONIC_LARGE}];
            case Races.FROG:
                return variants({approx:alt, face:alt ? Face.LIZARD : Face.FROG, arms:alt ? Arms.LIZARD : Arms.FROG,
                    legs:alt ? LowerBody.LIZARD : LowerBody.FROG, tongue:Tongue.CHAMELEON,
                    tone:["green","yellow","blue","red","light green"], tone2:"light green", iris:["yellow","orange"]}, [
                    {title:"青蛙"}, {title:"沼泽龙", horns:Horns.DRACONIC_X4_12_INCH_LONG, wings:Wings.DRACONIC_LARGE}
                ]);
            case Races.CHAMELEON:
                return [{approx:true, ears:alt ? Ears.LIZARD : Ears.CHAMELEON, eyes:Eyes.LIZARD, face:Face.LIZARD,
                    arms:Arms.LIZARD, legs:LowerBody.LIZARD, tail:Tail.LIZARD, coat:Skin.SCALES, cover:Skin.COVERAGE_COMPLETE,
                    iris:["orange","yellow"], scales:"light green", scales2:"emerald"}];
        }
        return [];
    }

    private static function serpent(race:Race, alt:Boolean):Object {
        var form:Object = {ears:Ears.SNAKE, eyes:Eyes.SNAKE, face:Face.SNAKE_FANGS,
            legs:LowerBody.NAGA, coat:Skin.SCALES, cover:Skin.COVERAGE_LOW};
        switch (race) {
            case Races.GORGON:
                form.eyes = Eyes.GORGON;
                form.hair = Hair.GORGON;
                break;
            case Races.VOUIVRE:
                form.ears = Ears.DRAGON;
                form.horns = Horns.DRACONIC_X4_12_INCH_LONG;
                form.arms = Arms.DRACONIC;
                form.wings = Wings.DRACONIC_LARGE;
                form.coat = Skin.DRAGON_SCALES;
                break;
            case Races.COUATL:
                form.hair = Hair.FEATHER;
                form.arms = Arms.HARPY;
                form.wings = Wings.COUATL;
                form.hairColor = "crimson";
                form.scales = "green";
                form.feather = "blue";
                break;
            case Races.HYDRA:
                form.arms = Arms.HYDRA;
                form.legs = LowerBody.HYDRA;
                form.hydra = 9;
                break;
            case Races.APOPHIS:
                form.eyes = Eyes.SNAKEFIENDISH;
                form.back = RearBody.COBRA_HOOD;
                form.tone = "light purple";
                form.hairColor = form.scales = ["black","midnight","midnight black"];
                break;
            case Races.MARILITH:
                form.approx = alt;
                form.eyes = alt ? Eyes.SNAKEFIENDISH : Eyes.MARILITH;
                form.arms = alt ? Arms.DEVIL : Arms.MARILITH;
                form.horns = Horns.DEMON;
                form.hairColor = "fiendish pink";
                form.tone = "fiendish blue";
                form.iris = "yellow";
                form.scales = ["fiendish dark pink","midnight purple","green"];
                break;
        }
        return form;
    }
}
}
