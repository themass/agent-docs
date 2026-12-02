/// 设计系统 "planeduel" tokens（specs/2026-12-01-multiplatform-ui-design.md §6.1–6.3）。
/// 与 H5 CSS 变量、小程序 uni.scss 逐值一致——三端同一套颜色/间距/圆角。
/// 对比度底线：正文 ≥7:1、按钮文字 ≥4.5:1；语义双编码（色+形状）见 board painter。
library;

import 'package:flutter/material.dart';

// ---- 色彩（§6.1）----
const Color pdBgBody = Color(0xFFF0F7FA);
const Color pdBgCard = Color(0xFFFFFFFF);
const Color pdBgRaised = Color(0xFFDDECF2);
const Color pdInk = Color(0xFF193B50);
const Color pdInkSoft = Color(0xFF526E7D);
const Color pdAccent = Color(0xFF126A9A);
const Color pdOnAccent = Color(0xFFFFFFFF);
const Color pdHit = Color(0xFF087D9F);
const Color pdKill = Color(0xFFB83F32);
const Color pdMiss = Color(0xFF587A89);
const Color pdWarn = Color(0xFF976000);
const Color pdOk = Color(0xFF217B55);

// ---- 行动层级（休闲对战游戏的通用做法：暖色只给"这一步就做"）----
// 大厅/结算只有一个金 CTA；蓝色 pdAccent 退到结构与信息位，绿色 = 次要确认。
const Color pdAction = Color(0xFFF5A623); // 主行动底（暖金）
const Color pdActionDeep = Color(0xFFB87700); // 主行动描边（立体感）
const Color pdOnAction = Color(0xFF3A2A00); // 主行动文字（深棕 7.1:1）
const Color pdGold = Color(0xFFFFC63B); // 星星 / 奖励高光
const Color pdGoldInk = Color(0xFF6E4E00); // 金底上的次级文字（4.7:1）
const Color pdSeaTop = Color(0xFFD8EFF6);
const Color pdSeaBottom = Color(0xFFC1E4EE);
const Color pdGridLine = Color(0x553F829D);
const Color pdStroke = Color(0xFFCADDE5);

// ---- 间距阶（§6.3）：4 的倍数全端统一 ----
const double pdSpace1 = 4;
const double pdSpace2 = 8;
const double pdSpace3 = 12;
const double pdSpace4 = 16;
const double pdSpace6 = 24;
const double pdSpace8 = 32;

// ---- 圆角（§6.3）----
const double pdRadiusCard = 12;
const double pdRadiusButton = 10;
const double pdRadiusCell = 4;
const double pdRadiusChip = 999;

// ---- 字号阶（§6.2）：display 34 / title 22 / body 15 / caption 12，行高 1.5 ----
// Rajdhani（显示）/ Figtree（正文）作为上架素材资产接入（见 store/ 素材清单）；
// 未打包前用系统默认，字距/字重先按战术感调。
const double pdDisplaySize = 34;
const double pdTitleSize = 22;
const double pdBodySize = 15;
const double pdCaptionSize = 12;

const TextStyle pdDisplay = TextStyle(fontSize: pdDisplaySize, fontWeight: FontWeight.w700, height: 1.5, letterSpacing: 2, color: pdInk);
const TextStyle pdTitle = TextStyle(fontSize: pdTitleSize, fontWeight: FontWeight.w600, height: 1.5, color: pdInk);
const TextStyle pdBody = TextStyle(fontSize: pdBodySize, fontWeight: FontWeight.w400, height: 1.5, color: pdInk);
const TextStyle pdCaption = TextStyle(fontSize: pdCaptionSize, fontWeight: FontWeight.w400, height: 1.5, color: pdInkSoft);
const TextStyle pdNumber = TextStyle(fontSize: pdBodySize, fontWeight: FontWeight.w600, height: 1.5, color: pdInk, fontFeatures: [FontFeature.tabularFigures()]);

/// 两层阴影 + 1px 内描边；不拟态、不玻璃（模糊只用于结算遮罩一处）。
BoxDecoration pdCard({Color fill = pdBgCard}) => BoxDecoration(
      color: fill,
      borderRadius: BorderRadius.circular(pdRadiusCard),
      border: Border.all(color: pdStroke),
      boxShadow: const [
        BoxShadow(color: Color(0x120F536D), blurRadius: 12, offset: Offset(0, 4)),
      ],
    );

/// 英雄按钮（全屏唯一的"开始 / 再来一局"）：暖金底 + 2px 深金描边 + 投影。
/// 一个页面最多一个，其他按钮一律不许抢这个配色。
ButtonStyle pdMainButton() => ButtonStyle(
      backgroundColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.disabled) ? pdBgRaised : pdAction),
      foregroundColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.disabled) ? pdInkSoft : pdOnAction),
      side: WidgetStateProperty.resolveWith((s) => BorderSide(color: s.contains(WidgetState.disabled) ? pdStroke : pdActionDeep, width: 2)),
      elevation: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.disabled) ? 0 : 5),
      shadowColor: WidgetStateProperty.all(const Color(0x40B87700)),
      textStyle: WidgetStateProperty.all(const TextStyle(fontSize: pdTitleSize, fontWeight: FontWeight.w800, height: 1.2)),
      padding: WidgetStateProperty.all(const EdgeInsets.symmetric(horizontal: pdSpace6, vertical: pdSpace4)),
      shape: WidgetStateProperty.all(RoundedRectangleBorder(borderRadius: BorderRadius.circular(14))),
    );

/// 次级按钮（确认弹层、加入好友房等）：accent 底，尺寸低于英雄按钮一档。
ButtonStyle pdPrimaryButton() => ButtonStyle(
      backgroundColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.disabled) ? pdBgRaised : pdAccent),
      foregroundColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.disabled) ? pdInkSoft : pdOnAccent),
      textStyle: WidgetStateProperty.all(const TextStyle(fontSize: pdBodySize, fontWeight: FontWeight.w700, height: 1.2)),
      padding: WidgetStateProperty.all(const EdgeInsets.symmetric(horizontal: pdSpace6, vertical: pdSpace3)),
      shape: WidgetStateProperty.all(RoundedRectangleBorder(borderRadius: BorderRadius.circular(pdRadiusButton))),
    );

ButtonStyle pdGhostButton() => ButtonStyle(
      backgroundColor: WidgetStateProperty.resolveWith((s) => s.contains(WidgetState.hovered) ? pdBgRaised : pdBgCard),
      foregroundColor: WidgetStateProperty.all(pdInk),
      side: WidgetStateProperty.all(const BorderSide(color: pdStroke)),
      textStyle: WidgetStateProperty.all(const TextStyle(fontSize: pdBodySize, fontWeight: FontWeight.w600, height: 1.2)),
      padding: WidgetStateProperty.all(const EdgeInsets.symmetric(horizontal: pdSpace4, vertical: pdSpace3)),
      shape: WidgetStateProperty.all(RoundedRectangleBorder(borderRadius: BorderRadius.circular(pdRadiusButton))),
    );

/// MaterialApp 主题：Material3 light + planeduel 色板。
ThemeData pdTheme() => ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      colorScheme: const ColorScheme.light(
        surface: pdBgBody,
        surfaceContainerLow: pdBgCard,
        surfaceContainer: pdBgRaised,
        primary: pdAccent,
        onPrimary: pdOnAccent,
        secondary: pdHit,
        error: pdKill,
        onSurface: pdInk,
        onSurfaceVariant: pdInkSoft,
      ),
      scaffoldBackgroundColor: pdBgBody,
      textTheme: const TextTheme(
        displayMedium: pdDisplay,
        titleLarge: pdTitle,
        bodyMedium: pdBody,
        bodySmall: pdCaption,
      ),
      appBarTheme: const AppBarTheme(backgroundColor: pdBgBody, foregroundColor: pdInk, elevation: 0, centerTitle: false),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: pdBgCard,
        contentPadding: const EdgeInsets.symmetric(horizontal: pdSpace3, vertical: pdSpace3),
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(pdRadiusButton), borderSide: const BorderSide(color: pdStroke)),
        focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(pdRadiusButton), borderSide: const BorderSide(color: pdAccent)),
        labelStyle: const TextStyle(color: pdInkSoft, fontSize: pdBodySize),
        hintStyle: const TextStyle(color: pdInkSoft, fontSize: pdBodySize),
      ),
      snackBarTheme: const SnackBarThemeData(backgroundColor: pdBgRaised, contentTextStyle: TextStyle(color: pdInk)),
    );
