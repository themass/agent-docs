/// 设计系统 "planeduel" tokens（specs/2026-12-01-multiplatform-ui-design.md §6.1–6.3）。
/// 与 H5 CSS 变量、小程序 uni.scss 逐值一致——三端同一套颜色/间距/圆角。
/// 对比度底线：正文 ≥7:1、按钮文字 ≥4.5:1；语义双编码（色+形状）见 board painter。
library;

import 'package:flutter/material.dart';

// ---- 色彩（§6.1）----
const Color pdBgBody = Color(0xFF0A0F1E); // 页面底（近黑靛蓝）
const Color pdBgCard = Color(0xFF141B2E); // 卡片/面板
const Color pdBgRaised = Color(0xFF1C2740); // 抬起层/悬停
const Color pdInk = Color(0xFFF4F7FB); // 主文本（非纯白，减眩光）
const Color pdInkSoft = Color(0xFF8FA3BF); // 次级文本（蓝灰）
const Color pdAccent = Color(0xFF22D3EE); // 主行动/选中/焦点（电光青）
const Color pdOnAccent = Color(0xFF06222B); // 主按钮上的文字
const Color pdHit = Color(0xFF51DFF8); // 命中（亮青）
const Color pdKill = Color(0xFFFF705D); // 击沉/危险（珊瑚）
const Color pdMiss = Color(0xFF3B4A63); // 未中（冷灰蓝点）
const Color pdWarn = Color(0xFFFFCE2F); // 倒计时告急
const Color pdOk = Color(0xFF5ED29C); // 成功/在线
const Color pdSeaTop = Color(0xFF101828); // 棋盘海面渐变顶
const Color pdSeaBottom = Color(0xFF0C1320); // 棋盘海面渐变底
const Color pdGridLine = Color(0x0FFFFFFF); // rgba(255,255,255,.06) 网格线
const Color pdStroke = Color(0x14FFFFFF); // 1px 内描边 rgba(255,255,255,.08)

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
        BoxShadow(color: Color(0x40000000), blurRadius: 8, offset: Offset(0, 2)),
        BoxShadow(color: Color(0x26000000), blurRadius: 24, offset: Offset(0, 8)),
      ],
    );

/// 主按钮：按压缩放 0.97（Material InkWell 自带）+ accent 底。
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

/// MaterialApp 主题：Material3 dark + planeduel 色板。
ThemeData pdTheme() => ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: const ColorScheme.dark(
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
