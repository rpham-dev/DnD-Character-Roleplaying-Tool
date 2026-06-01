import discord

class Character:
    def __init__(self, name: str):
        self.name = name
        self.class_name = "Adventurer"
        self.description = "A brave soul seeking adventure."
        self.gender = "male"
        self.equipment = []
        self.spells = []
        
    def get_embed(self) -> discord.Embed:
        embed = discord.Embed(title=f"{self.name} the {self.class_name}", description=self.description, color=discord.Color.blue())
        if self.equipment:
            embed.add_field(name="Equipment", value="\n".join(f"- {item}" for item in self.equipment), inline=False)
        if self.spells:
            embed.add_field(name="Spells", value="\n".join(f"- {spell}" for spell in self.spells), inline=False)
        return embed

class Bard(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Bard"
        self.gender = "female"
        self.description = "An inspiring magician whose power echoes the music of creation."
        self.equipment = ["Lute", "Rapier", "Leather Armor", "Diplomat's Pack"]
        self.spells = [
            "Vicious Mockery (inflicts psychic damage and disadvantage)",
            "Charm Person (makes a humanoid friendly to you)",
            "Healing Word (heals a creature you can see)"
        ]

class Mage(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Mage"
        self.gender = "male"
        self.description = "A scholarly magic-user capable of manipulating the structures of reality."
        self.equipment = ["Quarterstaff", "Arcane Focus", "Scholar's Pack", "Spellbook"]
        self.spells = [
            "Fire Bolt (hurls a mote of fire)",
            "Mage Hand (creates a spectral hand to manipulate objects)",
            "Magic Missile (creates three glowing darts of magical force)",
            "Shield (creates an invisible barrier of magical force)"
        ]

class Barbarian(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Barbarian"
        self.gender = "male"
        self.description = "A fierce warrior of primitive background who can enter a battle rage."
        self.equipment = ["Greataxe", "Two Handaxes", "Explorer's Pack", "4 Javelins"]

class Ranger(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Ranger"
        self.gender = "male"
        self.description = "A warrior who uses martial prowess and nature magic to combat threats on the edges of civilization."
        self.equipment = ["Longbow", "Shortsword", "Leather Armor", "Explorer's Pack"]

class Rogue(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Rogue"
        self.gender = "male"
        self.description = "A scoundrel who uses stealth and trickery to overcome obstacles and enemies."
        self.equipment = ["Rapier", "Shortbow", "Burglar's Pack", "Thieves' Tools"]

class Warlock(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Warlock"
        self.gender = "male"
        self.description = "A wielder of magic that is derived from a bargain with an extraplanar entity."
        self.equipment = ["Light Crossbow", "Arcane Focus", "Scholar's Pack", "Leather Armor"]
        self.spells = [
            "Eldritch Blast (fires a beam of crackling energy)",
            "Hex (curses a creature to take extra necrotic damage)"
        ]

class Paladin(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Paladin"
        self.gender = "female"
        self.description = "A holy warrior bound to a sacred oath."
        self.equipment = ["Longsword", "Shield", "Chain Mail", "Holy Symbol"]

class Druid(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Druid"
        self.gender = "male"
        self.description = "A priest of the Old Faith, wielding the powers of nature and adopting animal forms."
        self.equipment = ["Wooden Shield", "Scimitar", "Leather Armor", "Druidic Focus"]
        self.spells = [
            "Produce Flame (a flickering flame appears in your hand)",
            "Shillelagh (imbues a wooden weapon with nature's power)",
            "Entangle (grasping weeds and vines sprout from the ground)",
            "Cure Wounds (heals a creature you touch)"
        ]

class Cleric(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Cleric"
        self.gender = "female"
        self.description = "A priestly champion who wields divine magic in service of a higher power."
        self.equipment = ["Mace", "Chain Mail", "Shield", "Holy Symbol"]
        self.spells = [
            "Sacred Flame (flame-like radiance descends on a creature)",
            "Guidance (bestows divine guidance on a creature's action)",
            "Cure Wounds (heals a creature you touch)",
            "Bless (blesses up to three creatures with enhanced attacks and saves)"
        ]

class Fighter(Character):
    def __init__(self, name: str):
        super().__init__(name)
        self.class_name = "Fighter"
        self.gender = "male"
        self.description = "A master of martial combat, skilled with a variety of weapons and armor."
        self.equipment = ["Chain Mail", "Longsword", "Shield", "Light Crossbow"]

CLASS_MAP = {
    'bard': Bard,
    'mage': Mage,
    'barbarian': Barbarian,
    'ranger': Ranger,
    'rogue': Rogue,
    'warlock': Warlock,
    'paladin': Paladin,
    'druid': Druid,
    'cleric': Cleric,
    'fighter': Fighter
}
