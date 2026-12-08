#!/usr/bin/env bash
# ============================================================================
# Qwen3.8-27B через llama.cpp — drop-in замена LM Studio на :1234
# Аналог qwen-start.bat для Git Bash / Linux / macOS (WSL).
# Клиенту ничего не меняется: тот же base_url http://127.0.0.1:1234/v1
# ============================================================================
set -u

# --- Пути и параметры (поправить под свою машину) ---
LLAMA_DIR="$HOME/llama-cpp"                 # где лежит llama-server
MODEL="$HOME/.lmstudio/models/lmstudio-community/Qwen3.8-27B-GGUF/Qwen3.8-27B-Q4_K_M.gguf"
LOG="$LLAMA_DIR/server.log"
PORT=1234                                    # порт LM Studio — чтобы base_url не менялся

# --- Предполётные проверки ---
if [ ! -x "$LLAMA_DIR/llama-server" ] && [ ! -f "$LLAMA_DIR/llama-server.exe" ]; then
    echo "[ERROR] llama-server not found in $LLAMA_DIR"
    exit 1
fi
if [ ! -f "$MODEL" ]; then
    echo "[ERROR] Model not found: $MODEL"
    exit 1
fi
# Порт занят? (LM Studio уже слушает :1234 — второй сервер туда не встанет)
if netstat -an 2>/dev/null | grep -E "[:.]$PORT .*LISTEN" || ss -ltn 2>/dev/null | grep -q ":$PORT "; then
    echo "[ERROR] Port $PORT is busy. Stop LM Studio server first."
    exit 1
fi

# --- Аргументы llama-server, каждый со своим комментарием ---
args=(
    -m "$MODEL"
        # GGUF-файл модели: веса и квант в одном файле.
        # Веса: W = P × c — параметры (млрд) × байт/вес:
        #   FP16 = 2.0, Q8_0 ≈ 1.06, Q4_K_M ≈ 0.61
        # 8B ≈ 5.0 ГБ, 27B ≈ 16.5 ГБ. Другой квант = другой файл.

    -c 98304
        # Окно контекста: 96K токенов. KV-кэш растёт ЛИНЕЙНО по окну:
        #   KV = v × L_ctx × N_par × k
        #     v     — байта KV-кэша на один токен (см. формулу ниже)
        #     L_ctx — окно контекста, токенов (этот флаг, -c)
        #     N_par — слоты одновременных последовательностей (--parallel)
        #     k     — коэффициент KV-кванта: fp16 = 1.0, q8_0 = 0.5, q4_0 = 0.25
        #   v = 2 × L × H_kv × d_head × b_kv
        #     L     — число слоёв модели
        #     H_kv  — число KV-голов (GQA: их меньше, чем голов внимания)
        #     d_head — размер головы (эмбеддинг одной головы)
        #     b_kv  — байта на элемент кэша: fp16 = 2, q8_0 = 1, q4_0 = 0.5
        #   L / H_kv / d_head берём из карточки модели.
        # 8B (L=36, H_kv=8, d_head=128, fp16): v ≈ 0.14 МБ/токен →
        #   16k ≈ 2.4 ГБ, 96k ≈ 13.8 ГБ — вот зачем ниже квантование KV.
        # Дефолт мал и молча обрезает промпт.

    -ngl 99
        # Сколько слоёв унести на GPU: 99 = «все». Частичный offload
        # формально «работает», но скорость рушится —
        # лучше меньший квант целиком на GPU.

    -fa on
        # Flash attention: меньше память активаций, быстрее длинный контекст.
        # Обязателен для квантования KV-кэша ниже.

    -dev Vulkan0
        # Устройство рендера: первое Vulkan-устройство (GPU-сборка под Windows).
        # В CUDA-сборке флаг не нужен (или -dev cuda0); на macOS (Metal) — убрать.

    --cache-type-k q8_0
        # K-кэш в 8 бит: коэффициент k = 0.5 (fp16 = 1.0) → KV-память ÷2.

    --cache-type-v q4_0
        # V-кэш в 4 бита: k = 0.25. Гибрид K=q8_0 + V=q4_0 (кэш поровну K и V):
        #   k_eff = (0.5 + 0.25) / 2 = 0.375
        # те же 96k: 13.8 ГБ × 0.375 ≈ 5.2 ГБ — самый быстрый замер на ~96K ctx.
        # Если сборка не принимает V=q4_0 — поставить q8_0 (k = 0.5).
        # q4 по качеству заметнее — проверять eval-прогоном, как кванты весов.

    --alias qwen/qwen3.8-27b
        # Имя модели в API: клиенты шлют "model": "qwen/qwen3.8-27b".
        # Без --alias подставится имя GGUF-файла с путём — неудобно и хрупко.

    --host 127.0.0.1
        # Слушать только localhost: сервер не должен быть виден из сети.

    --port "$PORT"
        # 1234 = дефолтный порт LM Studio → в клиентах меняется только выбор модели.

    --parallel 1
        # Один слот одновременных последовательностей. Слоты — МНОЖИТЕЛЬ KV-кэша:
        #   KV = v × L_ctx × N_par → 96k × 4 слота = 384k токенов KV
        # Больше слотов = больше клиентов, но память выделяется под каждый слот сразу.

    --jinja
        # Применять chat-template из карточки модели; без него ломается
        # tool calling. Для чат-моделей 2025+ включать всегда.

    --no-webui
        # Не поднимать встроенный веб-чат llama-server — нужен только OpenAI API.

    --spec-type draft-mtp
        # Спекулятивный декодинг: черновые токены из MTP-головы модели
        # проверяются основной — decode ускоряется без второй модели-черновика.
)

# --- Старт: сервер в фоне, вывод в лог ---
"$LLAMA_DIR/llama-server" "${args[@]}" > "$LOG" 2>&1 &
SERVER_PID=$!

# --- Ждём готовности: /v1/models должен ответить (до 3 минут — грузим веса) ---
echo "Starting llama-server, waiting for http://127.0.0.1:$PORT/v1 ..."
for i in $(seq 1 90); do
    if curl -sf -o /dev/null "http://127.0.0.1:$PORT/v1/models"; then
        echo ""
        echo "Ready. API: http://127.0.0.1:$PORT/v1   model: qwen/qwen3.8-27b   pid: $SERVER_PID"
        echo "Log: $LOG"
        exit 0
    fi
    sleep 2
done

echo "[ERROR] Server did not start within 3 min. Log: $LOG"
kill "$SERVER_PID" 2>/dev/null
exit 1
