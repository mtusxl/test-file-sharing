from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from typing import List
import random
import zipfile
import io
from datetime import datetime, timedelta

app = FastAPI(title="Mock External API")

# Хранилище файлов
files_storage = {}
downloaded_files = set()
last_request_time = {}
request_count = {}
BLOCKED_IPS = set()

def generate_file_with_anomalies(filename: str, anomaly_type: str = None) -> str:
    """
    Генерирует файл с 500 цифрами, иногда добавляя аномалии.
    
    Типы аномалий:
    - 'biased': смещение в сторону определенных цифр
    - 'missing': отсутствие некоторых цифр
    - 'repeating': повторяющиеся последовательности
    - 'spike': резкий всплеск одной цифры
    - None: нормальное распределение
    """
    digits = list('0123456789')
    
    if anomaly_type is None:
        # Нормальное распределение
        return ''.join(random.choice(digits) for _ in range(500))
    
    elif anomaly_type == 'biased':
        # Смещение в сторону четных или нечетных
        if random.choice(['even', 'odd']) == 'even':
            biased_digits = ['0', '2', '4', '6', '8']
        else:
            biased_digits = ['1', '3', '5', '7', '9']
        return ''.join(random.choice(biased_digits + digits) for _ in range(500))
    
    elif anomaly_type == 'missing':
        # Отсутствие одной цифры
        missing = random.choice(digits)
        available = [d for d in digits if d != missing]
        return ''.join(random.choice(available) for _ in range(500))
    
    elif anomaly_type == 'repeating':
        # Повторяющиеся последовательности
        pattern = ''.join(random.choice(digits) for _ in range(10))
        return (pattern * 50)[:500]
    
    elif anomaly_type == 'spike':
        # Резкий всплеск одной цифры (40-50% всех цифр)
        spike_digit = random.choice(digits)
        result = []
        for _ in range(500):
            if random.random() < 0.45:  # 45% шанс получить цифру-спайк
                result.append(spike_digit)
            else:
                result.append(random.choice(digits))
        return ''.join(result)
    
    elif anomaly_type == 'trend':
        # Тренд: цифры увеличиваются или уменьшаются
        trend = random.choice(['increasing', 'decreasing'])
        result = []
        for i in range(500):
            if trend == 'increasing':
                base = (i // 50) % 10
            else:
                base = 9 - ((i // 50) % 10)
            # Добавляем немного шума
            noise = random.randint(-1, 1)
            digit = (base + noise) % 10
            result.append(str(digit))
        return ''.join(result)
    
    else:
        return ''.join(random.choice(digits) for _ in range(500))


def generate_test_files():
    """Generate test files with various anomalies"""
    
    # Нормальные файлы (первые 50)
    for i in range(1, 51):
        filename = f"file_{i:03d}.txt"
        files_storage[filename] = generate_file_with_anomalies(filename, None)
    
    # Файлы со смещением (51-80)
    for i in range(51, 81):
        filename = f"biased_{i:03d}.txt"
        files_storage[filename] = generate_file_with_anomalies(filename, 'biased')
    
    # Файлы с отсутствующими цифрами (81-110)
    for i in range(81, 111):
        filename = f"missing_{i:03d}.txt"
        files_storage[filename] = generate_file_with_anomalies(filename, 'missing')
    
    # Файлы с повторяющимися паттернами (111-140)
    for i in range(111, 141):
        filename = f"repeating_{i:03d}.txt"
        files_storage[filename] = generate_file_with_anomalies(filename, 'repeating')
    
    # Файлы со спайками (141-170)
    for i in range(141, 171):
        filename = f"spike_{i:03d}.txt"
        files_storage[filename] = generate_file_with_anomalies(filename, 'spike')
    
    # Файлы с трендом (171-200)
    for i in range(171, 201):
        filename = f"trend_{i:03d}.txt"
        files_storage[filename] = generate_file_with_anomalies(filename, 'trend')
    
    # Еще немного нормальных файлов для баланса (201-250)
    for i in range(201, 251):
        filename = f"normal_{i:03d}.txt"
        files_storage[filename] = generate_file_with_anomalies(filename, None)
    
    return files_storage

# Инициализация
generate_test_files()
print(f"Generated {len(files_storage)} test files with anomalies")


@app.get("/api/files/names")
async def get_names(x_candidate_id: str = None):
    """Get list of available file names"""
    # Rate limiting - увеличенные лимиты для тестирования
    client_id = x_candidate_id or "unknown"
    now = datetime.now()
    
    # Check if blocked
    if client_id in BLOCKED_IPS:
        remaining = 1800 - (now - last_request_time.get(client_id, now)).seconds
        if remaining > 0:
            raise HTTPException(
                status_code=403,
                detail=f"Blocked for {remaining} seconds"
            )
        else:
            BLOCKED_IPS.remove(client_id)
    
    # Rate limit: 50 запросов в минуту
    if client_id in request_count:
        if request_count[client_id] >= 50:
            BLOCKED_IPS.add(client_id)
            last_request_time[client_id] = now
            raise HTTPException(
                status_code=403,
                detail="Too many requests, blocked for 30 minutes"
            )
        request_count[client_id] += 1
    else:
        request_count[client_id] = 1
    
    # Reset counter after 60 seconds
    if client_id in last_request_time:
        if (now - last_request_time[client_id]).seconds > 60:
            request_count[client_id] = 0
    
    last_request_time[client_id] = now
    
    # Get files not yet downloaded
    available = [
        name for name in files_storage.keys()
        if name not in downloaded_files
    ]
    
    # Если файлов меньше 3, возвращаем все доступные
    if len(available) <= 3:
        return {"names": available}
    
    # Random 3-9 files
    count = random.randint(3, min(9, len(available)))
    selected = random.sample(available, count)
    
    return {"names": selected}


@app.post("/api/files/download")
async def download_files(request: dict):
    """Download files by names"""
    names = request.get("names", [])
    
    if len(names) > 3:
        raise HTTPException(
            status_code=400,
            detail="Maximum 3 files per request"
        )
    
    # Create ZIP in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            if name in files_storage:
                content = files_storage[name]
                zf.writestr(name, content)
    
    zip_buffer.seek(0)
    
    return Response(
        content=zip_buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=files.zip"}
    )


@app.post("/api/files/downloaded")
async def mark_downloaded(request: dict):
    """Mark files as downloaded"""
    names = request.get("names", [])
    
    for name in names:
        downloaded_files.add(name)
    
    return {"status": "ok", "marked": len(names)}


# Для запуска мок-сервера отдельно
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
