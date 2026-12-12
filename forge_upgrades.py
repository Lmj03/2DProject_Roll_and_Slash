from dataclasses import dataclass


@dataclass(frozen=True)
class ForgeUpgrade:
    name: str
    attribute: str
    amount: int | float
    cost: int
    description: str
    limit: int | float | None = None
    progress_attribute: str | None = None

    def describe(self, amount):
        return self.description.format(amount=amount, points=100 * amount)


# Provisional prices and effects, in the same order as the icon sheet.
FORGE_UPGRADES = (
    ForgeUpgrade('Base Attack', 'base_attack_power', 5, 30, '+{amount} attack power'),
    ForgeUpgrade('Base Health', 'max_hp', 10, 25, '+{amount} max health'),
    ForgeUpgrade('Base Critical Chance', 'base_crit_chance', 0.03, 35, '+{points:g} pp per buy',
                 limit=0.30, progress_attribute='forge_crit_bonus'),
    ForgeUpgrade('Base Critical Damage', 'crit_damage_multiplier', 0.15, 40, '+{points:g} percentage points'),
    ForgeUpgrade('Dice Cooldown', 'dice_cooldown_reduction', 0.05, 50, '-{points:g} pp per buy',
                 limit=0.50),
    ForgeUpgrade('Buff Dice Capacity', 'buff_dice_capacity', 1, 100, '+{amount} buff die slot', limit=2),
)
