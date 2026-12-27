// Trading Floor 1.1.9 未初始化进度。让 Create 0.5.1.j 在公共设置结束时一并注册三个触发器。
ForgeModEvents.onEvent('net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent', () => {
    Java.loadClass('com.cak.trading_floor.foundation.advancement.TFAdvancements').register()
})
