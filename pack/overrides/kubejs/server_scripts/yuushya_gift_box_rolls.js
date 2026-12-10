ServerEvents.blockLootTables(event => {
    const JsonParser = Java.loadClass('com.google.gson.JsonParser');

    function setRolls(box, rolls) {
        event.modify('yuushya:' + box + '_gift_box', table => {
            table.pools.get(0).getAsJsonObject().add('rolls', JsonParser.parseString(String(rolls)));
        });
    }

    setRolls('businessman', 3);
    setRolls('cook', 3);
    setRolls('electrician', 1);
    setRolls('gardener', 3);
});
