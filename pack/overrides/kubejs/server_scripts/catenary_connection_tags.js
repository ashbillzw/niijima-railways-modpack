ServerEvents.tags('block', event => {
    const anchors = [
        '#minecraft:fences',
        '#minecraft:trapdoors',
        'minecraft:chain',
        'minecraft:iron_bars',
        'pantographsandwires:insulator_brown',
        'pantographsandwires:insulator_green'
    ];
    event.add('pantographsandwires:catenary_headspan_connectable', anchors);
    event.add('pantographsandwires:support_wire_connectable', anchors);
});
