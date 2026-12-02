/**
 * 运营层纯函数单测（ops spec §5.1 打卡、§5.5 闯关）：打卡条文案 + 关卡地图三态分组。
 * 文案权威值：plan Task 9 Step 1（两条字面量逐字钉死）。
 */
import { describe, it, expect } from 'vitest'
import { CHECKIN_REWARDS, campaignGroups, checkinBarText, type CampaignLevelView } from '../src/ops'

describe('checkinBarText', () => {
  it('已打卡：连击与明日奖励（spec §5.1 字面量）', () => {
    expect(checkinBarText({ streak: 3, canCheckin: false, nextReward: 50 })).toBe('今日已打卡 · 连击 3 天 · 明日 +50')
  })
  it('未打卡：可点打卡，奖励是今日这一档（plan 字面量 "… · 打卡 +40"；streak 2 → 今天第 3 档 40）', () => {
    expect(checkinBarText({ streak: 2, canCheckin: true, nextReward: 40 })).toBe('连击 2 天 · 打卡 +40')
  })
  it('首日未打卡：不显示连击段', () => {
    expect(checkinBarText({ streak: 0, canCheckin: true, nextReward: 20 })).toBe('今日打卡 +20')
  })
  it('奖励表 7 档封顶 120（第 8 天回 day1 由服务端 streak 计算，前端只展示）', () => {
    expect(CHECKIN_REWARDS).toEqual([20, 30, 40, 50, 60, 80, 120])
  })
})

const lv = (seq: number, chapter: number): CampaignLevelView => ({ seq, chapter, label: `第${seq}关` })

describe('campaignGroups', () => {
  it('按章分组，三态 locked/available/cleared（严格解锁：最高通关+1 才可打）', () => {
    const levels = [lv(1, 1), lv(2, 1), lv(3, 2)]
    const groups = campaignGroups(levels, [{ seq: 1, won: true, bestMoves: 12 }])
    expect(groups.map((g) => g.chapter)).toEqual([1, 2])
    expect(groups[0]!.items.map((i) => i.state)).toEqual(['cleared', 'available'])
    expect(groups[1]!.items.map((i) => i.state)).toEqual(['locked'])
  })
  it('输过的关（won=false 也有进度行）仍可打：available，不惩罚', () => {
    const groups = campaignGroups([lv(1, 1), lv(2, 1)], [{ seq: 1, won: false, bestMoves: null }])
    expect(groups[0]!.items.map((i) => i.state)).toEqual(['available', 'locked'])
  })
  it('全通关：全 cleared，无 available', () => {
    const states = [1, 2].map((seq) => ({ seq, won: true, bestMoves: 9 }))
    const groups = campaignGroups([lv(1, 1), lv(2, 1)], states)
    expect(groups[0]!.items.map((i) => i.state)).toEqual(['cleared', 'cleared'])
  })
  it('无进度：第 1 关 available，其余 locked', () => {
    const groups = campaignGroups([lv(1, 1), lv(2, 1), lv(3, 1)], [])
    expect(groups[0]!.items.map((i) => i.state)).toEqual(['available', 'locked', 'locked'])
  })
  it('章顺序按首现 seq 升序，跨章不乱序', () => {
    const levels = [lv(1, 1), lv(2, 2), lv(3, 1)]
    const groups = campaignGroups(levels, [])
    expect(groups.map((g) => g.chapter)).toEqual([1, 2, 1])
  })
})
