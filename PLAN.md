# План развития интерфейсов (`zynthian-ui-synths`)

Аудит всех **32 LV2-виджетов** в `ui-synths.zyngui.lv2/` и дорожная карта их развития в соответствии с [SPEC.md](SPEC.md) и дизайн-системой [GEMINI.md](GEMINI.md) (Zynthian V5 800×480, Tomita `zyngui:apiVersion 1`).

---

## 1. Сводная матрица зрелости (все 32 виджета)

| Уровень | Виджеты | Состояние |
| :--- | :--- | :--- |
| **Тир A (Эталоны)** | `calf_sidechain_compressor`, `dexed`, `x42-comp` (mono/stereo), `x42-dpl` (mono/stereo), `calf_saturator`, `calf_tape_simulator`, `calf_transient_designer`, `calf_stereo_tools`, `dragonfly_hall_reverb`, `dragonfly_plate_reverb` | Богатая интерактивная графика на каждой вкладке, мульти-узлы, живые мониторы (где есть), адаптивные шрифты (кроме `calf_saturator` и `dragonfly_*`). |
| **Тир B (Сильные синты с отдельными слабыми вкладками)** | `surge_xt`, `vitalium`, `vaporizer2`, `monique`, `ripplerx`, `calf_organ`, `ob-xf`, `noize_mak3r`, `chowtapemodel` | Проработанные рабочие станции, но есть «пустые» вкладки без графики (только карточки параметров), неинтерактивные графики (например, Env в `calf_organ`, LFO/FX/Voices) и отсутствие `_fit_font` у 4 флагманских синтов. |
| **Тир C (Средние эффекты с UX-шероховатостями)** | `calf_reverb`, `dragonfly_room_reverb`, `shiroverb`, `tal-dub-3`, `luftikus`, `temper` | У каждой вкладки есть графика, но встречаются неинтуитивные 2D-привязки (разные оси графика и ручки), 1 узел вместо 2 на EQ или перекрытие зон управления. |
| **Тир D (Слабые — приоритет №1)** | `calf_crusher`, `argotlunar2`, `aether`, `calf_multi_chorus`, `yk_chorus` | Повторяющаяся графика на разных вкладках (один и тот же 2D-пэд на 3 вкладках), примитивные прямоугольники вместо DSP-визуализации, неинтерактивный осциллограф или неиспользуемые мониторы. |

---

## 2. Этап 0 — Системные улучшения (для всех 32 виджетов сразу)

Максимальный эффект на единицу усилий — исправляет общие проблемы, возникшие из-за копирования шаблона в 32 файла:

1. **Исправить баг контрастности треков и сетки (32/32 виджетов)**
   - *Проблема*: во всех 32 файлах `COL_TRACK` и `COL_PANEL` берут один и тот же `zynthian_gui_config.color_panel_bg` (незаполненная часть слайдеров сливается с фоном карточки на реальном Zynthian), а `COL_GRID` и `COL_BORDER` берут один и тот же `color_off` (сетка графиков слишком яркая и не отличается от рамок).
   - *Решение*: добавить в `ui_synths_common.py` единую функцию `build_palette()` с автоматическим расчётом контрастных оттенков (`COL_TRACK`, `COL_GRID`, `COL_PANEL_HI`) от базовых цветов темы Zynthian.

2. **Унифицировать `_fit_font` (сейчас отсутствует в 13/32 виджетах)**
   - *Затронуты*: `surge_xt`, `vitalium`, `vaporizer2`, `monique`, `aether`, `argotlunar2`, `calf_crusher`, `calf_multi_chorus`, `calf_saturator`, `dragonfly_hall_reverb`, `dragonfly_plate_reverb`, `dragonfly_room_reverb`, `yk_chorus`.
   - *Проблема*: длинные названия фильтров, режимов и параметров либо жестко обрезаются (`[:11]`), либо наезжают друг на друга на экране 800×480.
   - *Решение*: вынести кэшированный `fit_font()` и базовые примитивы (`draw_pill`, `draw_param_box`, `draw_vfader`, безопасный `reset_zctrl`) в `ui_synths_common.py` и подключить во всех виджетах.

3. **Унифицировать двойной тап (Double-Tap Reset)**
   - Сейчас 17 виджетов вызывают `z.reset_value()`, а 16 — `z.set_value(z.value_default, send=True)`. Привести к единому безопасному хелперу `reset_zctrl(z)` в `ui_synths_common.py`.

---

## 3. Этап 1 — Развитие самых слабых эффектов (Тир D)

### 3.1. `calf_crusher` (434 LOC, 3 вкладки)
- **Проблемы**:
  - Все 3 вкладки (`Crush`, `LFO`, `I/O & DC`) рисуют **один и тот же** график `Bits × Decimate`.
  - Нет визуализации LFO-модуляции и нет визуализации DC-смещения / каскада усиления.
- **План развития**:
  - `Crush`: оставить интерактивный `Bitcrusher Scope` (`X=Bits, Y=Decimate`), добавить отображение влияния `Morph` (плавный переход от синуса к ступенькам) и `Anti-Aliasing`.
  - `LFO`: сделать отдельный график модуляции частоты дискретизации во времени + 2D-пэд `X=LFO Rate, Y=LFO Depth`.
  - `I/O & DC`: сделать график передаточной характеристики с визуализацией `DC Offset` и `In/Out Gain` (2D-пэд `X=In Gain, Y=Out Gain` + маркер DC-смещения).

### 3.2. `argotlunar2` (541 LOC, 5 вкладок, 39 параметров)
- **Проблемы**:
  - 3 из 5 вкладок (`Grains`, `Pitch`, `Mix/Mod`) показывают один и тот же `Granular Cloud` (`IOT × Dur`).
  - На `Filter` кривая всегда рисуется как один колокол (Bandpass), игнорируя `filter_type` (LP/HP/BP/Notch).
  - На `Env` огибающая всегда рисуется трапецией, игнорируя `env_type`.
  - Значения параметров режутся через `[:11]`.
- **План развития**:
  - `Pitch`: визуализация высоты/глиссандо зёрен (диаграмма нотной сетки / сдвиг в полутонах + разброс `Pitch Var`) и 2D-пэд `X=Transpose, Y=Gliss` (или `Scale`/`Pitch Var`).
  - `Mix/Mod`: визуализация баланса `Dry / Wet / Feedback` + компактная индикация 3 слотов матрицы модуляции (`Mod 1..3`) с 2D-пэдом `X=Mix, Y=Feedback`.
  - `Filter`: отрисовывать реальную форму АЧХ в зависимости от `filter_type` (LP, HP, BP, Notch).
  - `Env`: отрисовывать реальную форму окна зерна (`env_type`: Hann, Tukey, Triangle, Exp и т.д.).
  - Подключить `_fit_font` вместо обрезки `[:11]`.

### 3.3. `aether` (636 LOC, 4 вкладки, 47 параметров)
- **Проблемы**:
  - 3 из 4 вкладок (`Mix & Space`, `Early`, `Late`) показывают один и тот же график и двигают `Late Delay × Feedback` (на вкладке `Early` свайп меняет параметры `Late`!).
  - На `EQ & Sat` рисуются 3 фильтра (`LoShlf`, `HiShlf`, `HiCut`), но двигать касанием можно только 1 узел (`HiShelf`).
- **План развития**:
  - `Mix & Space`: отдельная визуализация `Dry / Early / Late` + `Predelay` с 2D-пэдом `X=Predelay, Y=Mix` (или `Early × Late`).
  - `Early`: интерактивный граф ранних отражений (вертикальные тэпы + огибающая затухания) с 2D-пэдом `X=Early Taps / Length, Y=Tap Decay` (или `Diffusion`).
  - `Late`: оставить хвост реверберации с 2D-пэдом `X=Late Delay, Y=Feedback`.
  - `EQ & Sat`: заменить 1 узел на **3 независимых перетаскиваемых узла** (`L=LowShelf`, `H=HighShelf`, `C=HighCut`) прямо на логарифмической АЧХ.

### 3.4. `calf_multi_chorus` (458 LOC, 3 вкладки)
- **Проблемы**:
  - Вкладка `I/O & Mix` — просто плоский прямоугольник `Dry × Wet` без визуализации стерео-разброса и фазы голосов (`stereo`, `vphase`).
  - Вкладка `Filter` имеет 1 ручку (`X=Freq1, Y=Freq2`) вместо 2 частотных узлов на графике.
- **План развития**:
  - `Filter`: перевести на **2 независимых узла** `F1` и `F2` вдоль частотной оси (X = частота, Y = добротность `Q`).
  - `I/O & Mix`: добавить веерную/фазовую диаграмму голосов (показывает `Stereo` и `Voice Phase`) + полосы `Dry / Wet` с 2D-пэдом `X=Dry, Y=Wet`.

### 3.5. `yk_chorus` (347 LOC, 1 экран)
- **Проблемы**:
  - Осциллограф `Dual BBD LFO` полностью неинтерактивный.
- **План развития**:
  - Сделать осциллограф интерактивным 2D-пэдом (`X=Rate I, Y=Rate II`) с отображением точки и подписей частот.
  - Добавить визуальный индикатор стерео-расширения / активности BBD-линий I и II (в стиле Juno-60).

---

## 4. Этап 2 — Полировка эффектов среднего уровня (Тир C)

- **`calf_reverb`** (587 LOC):
  - На `EQ & Damp` заменить 1 узел (`X=BassCut, Y=TrebleCut`) на **2 узла** вдоль логарифмической частотной оси: `L` (`Bass Cut`) и `H` (`Treble Cut × HF Damp`).
  - На `Mix & I/O` заменить плоский прямоугольник на раздельную визуализацию `Dry / Wet` + стерео-баланс.
- **`dragonfly_room_reverb`** (580 LOC):
  - Дотянуть вкладку `Damp / EQ` до уровня `dragonfly_hall_reverb`: сделать **2 перетаскиваемых узла** (`Early Damp` и `Late Damp × Low Boost`), а также визуально выделить влияние `In Low/High Cut`.
- **`shiroverb`** (506 LOC):
  - Устранить конфликт осей на `Space & Tone`: сейчас ось X графика — частота (100 Гц..10 кГц), а X-координата перетаскиваемой точки — `Room Size`! Перейти к 2 узлам: `T` (`Tone × Damping` на частотной оси) и `R` (`Room Size × Bandwidth`), либо вынести `Room Size` в отдельную интерактивную рамку комнаты.
- **`tal-dub-3`** (639 LOC):
  - На вкладке `Dub Mix` 2D-узел `Dry × Wet` перекрывает график сатурации слева. Разделить область на 2 независимые интерактивные зоны: слева — перетаскиваемая кривая `Input Drive`, справа — прямые вертикальные фейдеры `DRY` и `WET`.
- **`luftikus`** (554 LOC):
  - Отображать на графике режим `MASTER` (ступенчатая индикация / сетка точного мастеринга) и `ANALOG` (маркер тёплого окраса).
  - Проверить доступность всех 5 полос + Air через энкодеры (добавить суб-банк на `EQ Bands`, если 5-я полоса не попадает на 4 энкодера).
- **`temper`** (469 LOC):
  - На вкладке `Distort` отображать живой вклад `Feedback` и `Saturation` рядом с кривой фазового искажения; добавить быстрый индикатор перегрузки/гармоник.
- **`chowtapemodel`** (806 LOC):
  - На `Tone/Comp → Tone` сделать узлы `Input Low Cut` и `Input High Cut` перетаскиваемыми прямо на графике (кривые уже рисуются).
  - На `Loss → Azim / OS` добавить визуализацию фазового сдвига азимута головок.

---

## 5. Этап 3 — Развитие слабых вкладок в синтезаторах (Тир B → Тир A)

| Синтезатор | Слабое место | Что развиваем |
| :--- | :--- | :--- |
| **`calf_organ`** | График огибающей на вкладке `Env` неинтерактивный (`hits=[]`) | Добавить перетаскиваемые узлы `A / D / S / R` с double-tap reset (как во всех остальных синтах). |
| **`ob-xf`** | Вкладки `Voices` и `Perf` — только карточки параметров; `LFO` неинтерактивный | На `Voices` добавить интерактивную диаграмму стерео-панорамы 8 голосов и detune/slop; на `LFO` сделать 2D drag `Rate × Depth`. |
| **`noize_mak3r`** | Вкладки `FX` и `Perf` без графики; `LFO` неинтерактивный | На `FX` добавить визуализацию активной цепи (Chorus / Delay / Reverb / Bitcrush / Drive) с 2D-пэдом выбранного эффекта; на `LFO` — 2D drag `Rate × Amount`. |
| **`monique`** | Вкладка `EQ/FX` без графики; нет `_fit_font` | Добавить интерактивную кривую 3-полосного EQ / Distortion / Delay-Reverb на `EQ/FX`; подключить `_fit_font`. |
| **`ripplerx`** | Вкладка `VelMod` без графики; `Model` неинтерактивный | На `VelMod` добавить график кривой Velocity / Modulation depth; на `Model` сделать перетаскивание `Inharmonicity × Ratio` прямо по спектру гармоник. |
| **`surge_xt`** | Вкладка `Mix/FX` без графики; `LFO` неинтерактивный; нет `_fit_font` | На `Mix/FX` добавить интерактивный микшер осцилляторов (вертикальные каналы OSC 1-3 / Noise / Ring) + схему FX-слотов; на `LFO` — 2D drag `Rate × Amp`; подключить `_fit_font`. |
| **`vitalium`** | Графики `FX` и `LFO` статичные (`hits=[]`); нет `_fit_font` | Сделать `FX`-визуализатор интерактивным 2D-пэдом (по аналогии с `vaporizer2`); добавить 2D drag на `LFO`; подключить `_fit_font`. |
| **`vaporizer2`** | Нет `_fit_font`; wavetable-осциллограф неинтерактивный | Подключить `_fit_font`; добавить 2D drag (`WT Pos × Phase/Morph`) прямо на осциллографе `Osc`. |

---

## 5.1. Отдельный трек — ZynAddSubFX (`legacy/zynthian_widget_zynaddsubfx.py` и/или LV2)

Сейчас виджет ZynAddSubFX лежит в `legacy/` (исключён из LV2-бандла `ui-synths.zyngui.lv2/`) и **действительно слабый**:
- Покрывает лишь ~35 базовых MIDI/макро-параметров исполнения (`Main`, `Filter`, `Mod`, `Glide`, `Tone`, `Voice`) — нет ADSynth/SUBSynth/PADSynth, огибающих ADSR, LFO, типов фильтра и встроенных FX.
- Содержит баг: на вкладке `Mod → PitchWheel` используется 8-значный hex (`#ff6b6b44`), который вызывает `TclError` в Tkinter.
- Не переведён на `RetainedCanvas`, `SynthsWidgetBase`, `_fit_font` и контрастную палитру.

**Как развить, увеличив количество настроек без перегрузки интерфейса** (ровно 6 вкладок × суб-банки/селекторы модулей на 4 энкодера):

| Вкладка | Суб-банки / селекторы (2-й уровень) | Визуализация и интерактив |
| :--- | :--- | :--- |
| **`Main`** | `Mix` · `Engines (ADD/SUB/PAD)` | 5 вертикальных фейдеров + крупные переключатели движков `ADD / SUB / PAD` + `ECO` |
| **`Osc/Tone`** | `ADSynth` · `SUBSynth` · `PADSynth` · `Bandwidth` | Интерактивный спектр гармоник / детюна + 2D-пэд `Bandwidth × Detune` |
| **`Filter`** | `Filter Core` · `Formant Res` · `Filter Type/Stages` | 2D-пэд `Cutoff × Reso` / `Res Center × BW` + pills выбора категории/типа фильтра |
| **`Env`** | Селектор `Amp` · `Filter` · `Freq` | Интерактивный график ADSR с перетаскиваемыми узлами + double-tap reset |
| **`LFO/Mod`** | `LFO (Amp/Flt/Freq)` · `ModWheel` · `PitchWheel` | Живая волна LFO (2D: `Rate × Depth`), кривая ModWheel, исправленная диаграмма PitchWheel |
| **`FX/Voice`** | `Part FX (1..3)` · `Glide` · `Voice/Vel` | Индикатор цепи FX (Reverb/Echo/Chorus/Dist/EQ) + кривые Portamento и Velocity |

**Проверено на устройстве (`root@zynthian.local`):**
1. **ZynAddSubFX LV2 на устройстве не установлен** (`lv2ls` → отсутствует). Используется **нативный OSC/MIDI-движок** `zynthian_engine_zynaddsubfx`.
2. В `/zynthian/zynthian-ui/zyngine/zynthian_engine_zynaddsubfx.py` (строка 138) уже есть загрузка виджета из `zyngui/widgets_user/zynthian_widget_zynaddsubfx.py` и открыт OSC-порт `ServerPort["zynaddsubfx_osc"]`.
3. Через OSC-клиент движка виджет может напрямую читать/менять глубокие параметры синтеза (`/part{ch}/kit0/adpars/...`, `/part{ch}/kit0/subpars/...`, `/part{ch}/kit0/padpars/...`, `/part{ch}/partefx0/...`), сохраняя компактную 6-вкладочную оболочку. (Установка в `widgets_user/` остаётся отдельной от LV2-бандла `ui-synths.zyngui.lv2/`.)

---

## 6. Этап 4 — Инфраструктура, тесты и стабилизация

1. **Починить падающий тест `test_patch_application_is_disabled_at_both_entrypoints`**
   - В `tests/test_install.py` ожидается 3 файла `*.patch` в `patches/`, сейчас найден 1 — проверить состояние каталога `patches/` и синхронизировать с требованиями `SPEC.md`.
2. **Расширить автотесты (`tests/test_widgets.py`)**
   - Проверка палитры: `COL_TRACK != COL_PANEL` и `COL_GRID != COL_BORDER` для всех 32 виджетов.
   - Проверка интерактивности: каждая вкладка любого виджета должна регистрировать валидные hitboxes (без «мёртвых» экранов), а симуляция drag + double-tap не должна падать с исключениями.
   - Проверка регрессии производительности: `RetainedCanvas` не создаёт лишние примитивы на неизменном кадре.
3. **Метаданные и проверка установки**
   - После изменений прогонять `python3 tools/update_metadata.py`, `./install.sh --check` и `python3 -m unittest discover -s tests -v`.
   - Визуальная проверка на реальном Zynthian V5 (800×480) после установки `./install.sh root@zynthian.local`.

---

## 7. Рекомендуемый порядок выполнения (Спринты)

- [x] **Спринт 1 (Фундамент)**: `ui_synths_common.py` (контрастная палитра, `_fit_font`, `reset_zctrl`) → прогон по всем 32 виджетам + регрессионный тест в `tests/test_widgets.py`.
- [x] **Спринт 2 (Тир D — слабые эффекты)**: `calf_crusher`, `argotlunar2`, `aether`, `calf_multi_chorus`, `yk_chorus`.
- [x] **Спринт 3 (Тир C — полировка эффектов)**: `calf_reverb`, `dragonfly_room_reverb`, `shiroverb`, `tal-dub-3`, `luftikus`, `temper`, `chowtapemodel`.
- [x] **Спринт 4 (Тир B — синты, часть 1)**: `calf_organ`, `ob-xf`, `noize_mak3r`, `ripplerx`.
- [x] **Спринт 5 (Тир B — флагманские синты, часть 2)**: `monique`, `surge_xt`, `vitalium`, `vaporizer2` + прогон тестов и `./install.sh --check`.
- [x] **Спринт 6 (Отдельный трек — ZynAddSubFX)**: расширение параметров нативного OSC-движка (ADD/SUB/PAD, ADSR, LFO, Filter Type, Part FX) через суб-банки без перегрузки 6 вкладок, исправление бага `#RRGGBBAA` на `PitchWheel`.
