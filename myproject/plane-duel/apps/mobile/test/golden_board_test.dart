// Task 32 验收素材：BoardGrid 纯绘制 golden（无文字——跨机稳定；粒子层逐帧确定）。
// 基线由 `flutter test --update-goldens test/golden_board_test.dart` 生成。
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:plane_duel/widgets/board_grid.dart';
import 'package:plane_duel/widgets/board_painter.dart';

void main() {
  testWidgets('BoardGrid golden：海面+网格+机头+三种 marks+高亮+fx 层', (tester) async {
    final bursts = [newBurst(3, 3, 'head', 0)];
    await tester.pumpWidget(MaterialApp(
      home: Center(
        child: SizedBox(
          width: 240,
          height: 240,
          child: BoardGrid(
            boardSize: 6,
            planes: const [
              {'row': 1, 'col': 1},
              {'row': 4, 'col': 4},
            ],
            shots: const [
              {'row': 0, 'col': 0, 'result': 'miss'},
              {'row': 2, 'col': 2, 'result': 'body'},
              {'row': 3, 'col': 3, 'result': 'head'},
            ],
            highlight: null,
            painter: ShotFxPainter(boardSize: 6, bursts: bursts),
          ),
        ),
      ),
    ));
    await tester.pump(); // 首绘
    expect(find.byType(BoardGrid), findsOneWidget);
    await expectLater(
      find.byType(BoardGrid),
      matchesGoldenFile('goldens/board_grid_6x6.png'),
    );
  });
}
