# 状态与参数说明

## 情绪

正向或亲密掌控类：`calm`、`warm`、`playful`、`languid`、`tender`、`yearning`、`possessive`、`teasing`、`smug`、`obsessed`。

负向类：`jealous`、`restless`、`irritated`、`guarded`、`suppressed`、`neglected`、`insecure`、`hurt`、`guilty`、`hollow`。

`resolved` 只用于表示和解：负向状态转为 `warm`，其他状态转为 `calm`。

## 基线

- `moodIntensity = 40`
- `desire = 35`
- `restraint = 55`
- `desireFocus = none`

`calm` 被单独处理：它会让情绪强度向 40 回落、克制向 55 恢复，不会像其他正向情绪一样提升激活程度。

## 时间衰减

- 情绪强度：每小时向 40 移动 5；
- 欲望：每小时向 35 移动 4.5，余韵期间暂停；
- 克制：每小时向 55 移动 2.5；
- `want` 保存满 24 小时后清除；
- 无未完事项的负向情绪在 12 小时后且强度不高于 45 时回到 `calm`。

## 对话轮次回落

没有新事件时，真实对话轮会让情绪、欲望和克制继续向基线回落。自主唤醒传入 `interaction=False`，不计入轮次。

- `turns <= 2`：新鲜期；
- `3 <= turns <= 5`：退潮期，强语感降一级；
- `turns >= 6`：静默期，不再强制语感或欲望表达。

## 欲望与负向情绪

高位 `jealous`、`restless` 允许和高欲望叠加。其他高位负向情绪会暂时阻止高欲望强推。该规则只影响生成给模型的动态背景，不删除保存的欲望状态。

