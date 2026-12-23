const NiijimaKeys = (() => {
'use strict';
// 编辑区。场景按顺序叠加分组，后组覆盖前组的同一组合键。同组多项并列，供核对。
// 每条格式为 [组合键, 键帽短名, 预期行为, 来源, 可选的待处理重叠组]。
const scenes = {
  play: ['常规游玩', 'M', 'base world play move'],
  inventory: ['背包与 JEI', 'R', 'base jei inventory'],
  recipes: ['JEI 配方', 'Back', 'base jei recipes'],
  search: ['JEI 搜索框', 'Up', 'base search'],
  cheat: ['JEI 取物模式', 'LeftClick', 'base jei inventory cheat'],
  map: ['Xaero 世界地图', 'RShift', 'base map'],
  chat: ['聊天', 'Tab', 'base chat'],
  pen: ['蓝图与笔', 'RightClick', 'base world move pen'],
  schematic: ['操作蓝图', 'F4', 'base world move schematic'],
  car: ['乘坐汽车', 'R', 'base world car'],
  driver: ['驾驶汽车', 'W', 'base world car driver'],
  train: ['驾驶列车', 'Space', 'base world train'],
  plane: ['驾驶飞机', 'Up', 'base world plane'],
  broom: ['骑乘扫帚', 'C', 'base world broom'],
  cannon: ['操作炮架', 'C', 'base world cannon'],
  radar: ['双筒望远镜', 'V', 'base world move radar'],
  inbox: ['邮箱', 'Enter', 'base inbox']
};
const mc='Minecraft', create='机械动力', voice='Simple Voice Chat', jei='JEI', ysm='Yes Steve Model';
const xaero='Xaero’s World Map', maid='女仆仓储管理', railway='Steam ’n’ Rails';
const saveBar=['C','保存','创造模式下配合数字键 1–9 保存快捷栏',mc];
const loadBar=['X','加载','创造模式下配合数字键 1–9 加载快捷栏',mc];
const voiceMenu=['V','语音','未开镜时打开语音聊天菜单，首次使用时进入语音引导',voice];
const recordTarget=['V','记录','双筒望远镜开镜时记录瞄准的方块坐标，不打开语音菜单','Create Radar'];
const worldMap=['Ctrl+M','地图','打开世界地图',xaero];
const route=['Ctrl+R','路线','显示路线叠加层时打开路线选项','Create Railways Navigator'];
const clearSearch=['RightClick','清空','右键清空搜索框',jei];
const listKeys=[
  ['LeftClick','配方','点击物品列表中的物品查看配方',jei],
  ['RightClick','用途','点击物品列表中的物品查看用途',jei],
  clearSearch
];
const searchKeys=[
  ['Up','历史','搜索框中选择上一条搜索记录',jei],['Down','历史','搜索框中选择下一条搜索记录',jei],
  clearSearch
];
const slotKeys=[
  ['LeftClick','取放','在普通槽位中取放物品',mc],
  ['RightClick','取放','在普通槽位中拿起半组或放下一个物品',mc],
  ['Shift+LeftClick','转移','快速移动槽位内的物品',mc],
  ['Shift+LeftClick','填充','从收藏的配方填入材料',jei]
];
const inputKeys=[
  ['RShift','输入法','在文本框中使用 DISABLE_IM 模式时，松开右 Shift 解除输入法锁定','IMBlocker'],
  ['Back','退格','删除光标前的文字',mc],['Del','删除','删除光标后的文字',mc]
];
const groups={
  base:[
    ['F2','截图','截取游戏画面',mc],
    ['F11','全屏','切换窗口模式','Chloride']
  ],
  world:[
    ['Esc','菜单','打开游戏菜单',mc],['F1','界面','显示或隐藏游戏界面',mc],
    ['F3','调试','显示或隐藏调试信息',mc],['F5','视角','切换视角',mc],['F6','模型','切换第一人称下自己的身体模型','First-person Model'],
    ['Tab','玩家','查看在线玩家列表',mc],['T','聊天','打开聊天栏',mc],
    ['/','命令','打开命令输入栏',mc],['P','社交','打开社交互动界面',mc],
    ['L','进度','打开进度界面',mc],['E','背包','打开背包',mc],
    ['F','换手','交换主手与副手物品',mc],['Q','丢弃','丢弃手中一件物品',mc],
    ['Ctrl+Q','丢弃','丢弃手中整组物品',mc],
    ['M','地图','打开 FTB 区块地图','FTB Chunks'],worldMap,[']','设置','打开世界地图设置',xaero],
    ['-','缩小','缩小小地图','FTB Chunks'],['=','放大','放大小地图','FTB Chunks'],
    ['Del','队伍','打开队伍界面','FTB Teams'],['Alt+G','饰品','打开饰品栏。手持能触发铁路轮盘的物品时，左 Alt 优先打开轮盘','Curios'],
    ['Alt+M','静音','切换麦克风静音。手持能触发铁路轮盘的物品时，左 Alt 优先打开轮盘',voice],['N','语音','启用或停用语音聊天',voice],
    voiceMenu,
    ['I','工具箱','附近有工具箱时按住打开轮盘，松开关闭',create],
    ['J','箭袋','装备箭袋时打开箭袋选择栏','Supplementaries'],
    ['G','引擎','切换喷气背包开关','Create Jetpack'],['H','悬停','切换喷气背包悬停模式','Create Jetpack'],
    ['`','缩放','按住放大视野','Chloride'],saveBar,loadBar,
    ['K','光影','切换光影开关','Oculus'],['O','光影','选择光影包','Oculus'],
    ['Alt+R','重载','重新加载光影','Oculus'],
    ['Z','动作','打开动画轮盘',ysm],['Alt+Y','模型','选择玩家模型',ysm],
    ['Alt+L','锁定','锁定动画轮盘',ysm],['Alt+B','调试','调试动画',ysm],
    ['Alt+P','渲染','打开额外玩家渲染',ysm],
    ['Num0','设置','打开 Jade 配置','Jade'],['Num1','显示','切换信息框显示','Jade'],
    ['Num2','流体','切换流体信息显示','Jade'],['Num5','朗读','朗读目标信息','Jade'],
    ['R','配方','查看目标方块配方','Jade'],route,
    ['U','用途','查看目标方块用途','Jade'],['Alt+U','复制','对准告示牌，复制牌面四行文字','PictureSign'],
    ['LAlt','转向架','手持铁道机壳时打开转向架菜单。两手都能打开铁路轮盘时，主手优先',railway],
    ['LAlt','轮换','手持可轮换样式的机车金属等物品时打开轮换菜单。铁路轮盘优先于左 Alt 组合键',railway],
    ['LAlt','搬运','双手空时按住并右键搬运目标，不能搬运 Copycats 方块','Carry On'],
    ['LAlt','填充','主手或副手持材质，按住并右键填充多部件伪装方块的空白部分','Copycats+'],
    ['LAlt','标记','手持存储定义时按住透视绑定的箱子，松开后结束透视',maid],
    ['Alt+Wheel','模式','未潜行时按住左 Alt，主手拿合成指南切换特殊模式，拿进度表选择设置项。已潜行时，左 Alt 不改变滚轮操作',maid],
    ['Alt+Wheel','切栏','空手或拿石头等普通物品时切栏。未潜行时，主手拿存储定义或物流指南也切栏',mc],
    ['Alt+Wheel','轮盘','铁路轮盘已打开时只操作轮盘',railway],
    ['LeftClick','挖掘','挖掘方块或攻击',mc],['RightClick','使用','使用物品或与方块交互',mc],
    ['Middle','选取','选取目标方块',mc],['Wheel','切栏','切换快捷栏槽位',mc],
    ...Array.from({length:9},(_,i)=>[String(i+1),'栏'+(i+1),'选择快捷栏第 '+(i+1)+' 格',mc])
  ],
  play:[
    voiceMenu,recordTarget,
    ['Shift+Wheel','模式','潜行时按主手工具操作，同时按住左 Alt 也一样。存储定义切换操作模式，保留绑定的箱子。物流指南切换物流模式',maid],
    ['Shift+Wheel','步骤','潜行时，合成指南切换合成步骤，进度表修改选中项的值',maid],
    ['Shift+Wheel','切栏','主手为空或拿石头等普通物品时切栏，副手的仓储工具不影响操作',mc]
  ],
  move:[
    ['W','前进','向前移动',mc],['A','向左','向左移动',mc],['S','后退','向后移动',mc],['D','向右','向右移动',mc],
    ['Space','跳跃','跳跃',mc],['LCtrl','疾跑','疾跑',mc],['LShift','潜行','潜行',mc],
    ['LShift','详情','显示目标的详细信息','Jade']
  ],
  jei:[
    ['A','收藏','收藏或取消收藏指向的物品',jei],['R','配方','查看物品配方',jei],
    ['U','用途','查看物品用途',jei],['W','思索','指向支持思索的物品时长按查看演示',create],
    ['Ctrl+F','搜索','聚焦搜索框',jei],['Ctrl+O','列表','切换物品列表显示',jei],
    ['PgUp','上页','上一页配方',jei],['PgDn','下页','下一页配方',jei],
    ['Shift+PgUp','上类','上一个配方类别',jei],['Shift+PgDn','下类','下一个配方类别',jei],
    ['LCtrl','详情','指向书签时按住查看详情',jei],
    ['Ctrl+LeftClick','取物','有权限时点击 JEI 配置按钮切换取物模式',jei],
    ['Ctrl+LeftClick','隐藏','编辑模式下隐藏或显示单个物品',jei],
    ['Ctrl+LeftClick','填充','从收藏的配方尽量填满材料',jei],
    ['Ctrl+RightClick','隐藏','编辑模式下切换同类物品的隐藏状态',jei]
  ],
  inventory:[
    ['Esc','关闭','关闭背包',mc],['E','关闭','关闭背包',mc],
    ['L','锁定','切换背包中邮箱按钮的拖动锁定','Inbox'],
    ['F','换手','把指向的物品与副手交换',mc],['Q','丢弃','从指向的槽位丢弃一件物品',mc],
    ['Ctrl+Q','丢弃','丢弃指向的整组物品',mc],
    ...listKeys,...slotKeys,
    ['Shift+LeftClick','填入','从物品列表快捷填入虚拟原料，例如过滤槽',jei],
    ...Array.from({length:9},(_,i)=>[String(i+1),'换'+(i+1),'与快捷栏第 '+(i+1)+' 格交换物品',mc])
  ],
  recipes:[
    ...listKeys,
    ['LShift','暂停','按住暂停配方中的原料轮换',jei],
    ['LAlt','材料','按住左 Alt 点击配方转移按钮，请求材料',maid],
    ['Alt+LeftClick','材料','按住左 Alt 点击配方转移按钮，请求材料',maid],
    ['Back','返回','返回上一个配方页面',jei],['Esc','关闭','关闭配方界面',jei]
  ],
  search:[...searchKeys,...inputKeys,['Esc','退出','退出搜索框输入',jei]],
  cheat:[
    ['LeftClick','取物','在物品列表中取一个物品',jei],
    ['RightClick','取物','在物品列表中取一个物品',jei],clearSearch,
    ['Middle','取物','在物品列表中取一组物品',jei],
    ['Shift+LeftClick','取物','在物品列表中取一组物品',jei],
    ...slotKeys
  ],
  map:[
    ['RShift','确认','等待选择多世界地图时快速确认当前选择',xaero],
    [']','设置','打开世界地图设置',xaero],['Esc','关闭','关闭世界地图',xaero]
  ],
  chat:[
    ...inputKeys,['Tab','补全','补全命令或玩家名',mc],['Enter','发送','发送聊天消息或执行命令',mc],
    ['Esc','关闭','关闭聊天栏',mc]
  ],
  pen:[
    ['RightClick','选区','右键依次选定两个对角，再次右键保存蓝图',create],
    ['LCtrl','距离','指向空中时按住，按指定距离选点',create],
    ['Ctrl+Wheel','选区','选点时调整距离，选区完成后指向一面调整大小',create],
    ['Shift+RightClick','清除','潜行时右键清除选区',create]
  ],
  schematic:[
    ['F4','工具','按住 F4 并滚动滚轮切换蓝图工具，松开确认',create],
    ['RightClick','部署','在地形上部署蓝图，或在创造模式下确认打印',create],
    ['Shift+RightClick','输入','潜行时右键打开精确输入',create],
    ['Ctrl+Wheel','调整','工具菜单关闭时，按当前工具调整部署距离、水平位置或高度，旋转 90° 或沿指向的面翻转',create]
  ],
  car:[['R','换座','切换到下一个空座，满座时留在原位','RIAutomobility']],
  driver:[
    ['W','加速','加速'],['S','倒车','刹车或倒车'],['A','左转','向左转向'],['D','右转','向右转向'],['Space','漂移','漂移']
  ].map(row=>[...row,'RIAutomobility']),
  train:[
    ['W','前进','向前驱动列车',create],['S','倒车','反向驱动列车',create],
    ['A','左岔','在道岔处选择左侧线路',create],['D','右岔','在道岔处选择右侧线路',create],
    ['Space','进站','接近车站时按住以停靠',create],['LCtrl','鸣笛','列车装有汽笛时鸣笛',create],
    worldMap,route,
    ...['Ctrl+M','Ctrl+R'].map(combo=>[combo,'鸣笛','列车装有汽笛时，左 Ctrl 同时鸣笛，右 Ctrl 不鸣笛',create]),
    ['LShift','退出','结束驾驶，随后按实际潜行状态处理滚轮',create],
    ['Wheel','速度','接管驾驶台后，普通滚轮调节目标速度，拿着合成指南或进度表也一样。仅乘坐时不调速',create],
    ['Alt+Wheel','模式','按住左 Alt，主手拿合成指南切换特殊模式，拿进度表选择设置项。不调速、不切栏',maid],
    ['Alt+Wheel','速度','空手或主手拿石头、存储定义、物流指南时仍调速。松开左 Alt 后普通滚轮恢复调速',create],
    ['Alt+Wheel','轮盘','铁路轮盘已打开时只操作轮盘',railway],
    ['F4','工具','手持蓝图时按住打开工具菜单，滚动只切换工具，松开确认',create],
    ['Ctrl+Wheel','调整','蓝图工具菜单关闭且当前工具支持时，只调整工具参数。左 Ctrl 仍可能鸣笛',create]
  ],
  plane:[
    ['Up','加速','增大油门'],['Down','减速','减小油门'],['W','抬头','向上俯仰'],['S','低头','向下俯仰'],
    ['Left','左转','向左偏航'],['Right','右转','向右偏航'],['X','背包','直接打开飞机物品栏，打开后数字键由界面处理'],
    ['C','投放','有可投放的载荷时按下即投放，继续按住 C 可配合数字键保存创造快捷栏'],['Space','上升','驾驶直升机时上升']
  ].map(row=>[...row,'简易飞机']).concat([saveBar,loadBar]),
  broom:[['C','下车','骑扫帚时松开 C 下车，中途按过数字键也会下车','车万女仆'],saveBar],
  cannon:[
    ['C','模式','按住切换炮架控制模式，仍可配合数字键保存创造快捷栏','机械动力大炮'],saveBar,
    ['LeftClick','开火','发射当前受控的火炮','机械动力大炮']
  ],
  radar:[
    recordTarget,voiceMenu,
    ['LeftClick','开火','通过关联的火控系统开火','Create Radar']
  ],
  inbox:[
    ['Enter','领取','领取邮件附件','Inbox'],['Del','删除','删除邮件','Inbox'],['Esc','关闭','关闭邮箱','Inbox']
  ]
};
// 键盘布局。每个 1u 占四格，功能区与导航区按物理位置排列。
const layers=['普通','Alt','Ctrl','Shift'];
const names={LShift:'Shift',RShift:'Shift',LCtrl:'Ctrl',RCtrl:'Ctrl',LAlt:'Alt',RAlt:'Alt',LWin:'Win',RWin:'Win',
  Back:'Backspace',Caps:'Caps',Left:'←',Up:'↑',Down:'↓',Right:'→',Print:'PrtSc',Scroll:'ScrLk',
  LeftClick:'左键',RightClick:'右键',Middle:'中键',Wheel:'滚轮',NumLock:'Num',NumEnter:'Enter'};
const mouse=['LeftClick','Middle','RightClick','Wheel'];
const keys=[];
function row(bank,y,items,x=0){
  for(const item of items){
    const [id,width=4,height=1]=Array.isArray(item)?item:[item];
    if(id)keys.push({id,bank,x,y,width,height});
    x+=width;
  }
}
row(0,1,['Esc',['',4],'F1','F2','F3','F4',['',2],'F5','F6','F7','F8',['',2],'F9','F10','F11','F12']);
row(0,3,['`',...'1234567890-=',['Back',8]]);
row(0,4,[['Tab',6],...'QWERTYUIOP[]',['\\',6]]);
row(0,5,[['Caps',7],..."ASDFGHJKL;'",['Enter',9]]);
row(0,6,[['LShift',9],...'ZXCVBNM,./',['RShift',11]]);
row(0,7,[['LCtrl',5],['LWin',5],['LAlt',5],['Space',25],['RAlt',5],['RWin',5],['Menu',5],['RCtrl',5]]);
row(1,1,['Print','Scroll','Pause']);
row(1,3,['Ins','Home','PgUp']);
row(1,4,['Del','End','PgDn']);
row(1,6,['Up'],4);
row(1,7,['Left','Down','Right']);
row(2,3,['NumLock','Num/','Num*','Num-']);
row(2,4,['Num7','Num8','Num9',['Num+',4,2]]);
row(2,5,['Num4','Num5','Num6']);
row(2,6,['Num1','Num2','Num3',['NumEnter',4,2]]);
row(2,7,[['Num0',8],'Num.']);
const label=id=>names[id]??id.replace(/^Num/,'');
function chord(id,layer){
  let name=label(id);
  if(/^Num/.test(id)&&id!=='NumLock')name='Num '+name;
  if(/^[LR](Shift|Alt|Ctrl|Win)$/.test(id))name=(id[0]==='L'?'左 ':'右 ')+name;
  return (layer==='普通'?'':layer+' + ')+name;
}
function splitCombo(combo){
  const match=/^(Alt|Ctrl|Shift)\+(.+)$/.exec(combo);
  return match?match.slice(1):['普通',combo];
}
function bindings(scene,layer){
  const result=new Map();
  for(const group of scenes[scene][2].split(' ')){
    const local=new Map();
    for(const [combo,...action] of groups[group]){
      const [mod,id]=splitCombo(combo);
      if(mod!==layer)continue;
      if(!local.has(id))local.set(id,[]);
      local.get(id).push(action);
    }
    for(const [id,actions] of local)result.set(id,actions);
  }
  return result;
}
return { scenes, groups, layers, keys, mouse, label, chord, splitCombo, bindings };
})();
