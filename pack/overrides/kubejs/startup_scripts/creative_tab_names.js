// 这些分类直接写死了标题。只替换标题组件，不改分类 ID、顺序或物品。
if (Platform.isClientEnvironment()) {
  [
    'crystal_clear:crystal_clear_tan',
    'interiors:main',
    'create_central_kitchen:base',
    'rsgauges:rsgauges',
    'kubejs:tab',
    'vanillabackport:vanilla_backport'
  ].forEach(id => {
    StartupEvents.modifyCreativeTab(id, event => {
      event.setDisplayName(Text.translate('itemGroup.niijima.' + id.split(':')[0]))
    })
  })
}
