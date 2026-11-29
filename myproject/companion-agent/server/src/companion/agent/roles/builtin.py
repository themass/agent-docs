"""内置人格 id 的唯一出处（persona 线的「随包发布的她」名单）。

为什么单独一个叶子模块：这份 id 名单原先散在 ``bootstrap.platform.BUILTIN_PERSONA_IDS``
和 ``bootstrap.catalog_cache._RESERVED_IDS`` 两处（后者注释写着「与 platform 一致」，
靠人维持）。两处不一致不会报错——只会让角色目录的撞名闸少认一个角色，
即新角色可能被目录里的 md 顶掉，而列表页看起来一切正常。

叶子模块（不 import 任何 companion 子包）让两边都能引用同一份数据，
不必在 prewarm 路径上把整个 platform 拉进来（那正是 stage-6 要避免的重 import）。

真源仍是 ``agent/characters/*.v2.json`` 本身；``tests/test_builtin_personas.py``
钉「这份名单 == 卡目录」，加卡不更名单会在 CI 红。
"""

from __future__ import annotations

#: 内置人格的稳定 id（与 ``agent/characters/<id>.v2.json`` 一一对应）。
BUILTIN_PERSONA_IDS = frozenset({"linche", "sudai", "shenzhiwei", "taotao"})
