import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

FOLDER_ID = os.getenv("YANDEX_FOLDER_ID")
API_KEY = os.getenv("YANDEX_API_KEY")

if not FOLDER_ID or not API_KEY:
    print("❌ Ошибка: Укажите YANDEX_FOLDER_ID и YANDEX_API_KEY в файле .env")
    exit(1)

def classify_task(task_text):
    """Классифицирует задачу через YandexGPT"""
    
    prompt = f"""
Ты — AI-помощник для классификации задач в IT-проекте.

Проанализируй задачу и определи её тип:
- bug (ошибка, сбой, неработающая функция)
- feature (новая функциональность)
- question (вопрос, как что-то сделать)
- improvement (улучшение производительности, рефакторинг)

Задача: "{task_text}"

Напиши также краткое решение или план действий (1 предложение).

Ответь строго в формате JSON:
{{"category": "bug", "solution": "Проверить логи и исправить ошибку"}}
"""
    
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    
    body = {
        "modelUri": f"gpt://{FOLDER_ID}/yandexgpt-lite",
        "completionOptions": {
            "temperature": 0.3,
            "maxTokens": 250
        },
        "messages": [
            {"role": "system", "text": "Ты помощник для классификации IT-задач. Отвечай только в формате JSON."},
            {"role": "user", "text": prompt}
        ]
    }
    
    headers = {
        "Authorization": f"Api-Key {API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.post(url, headers=headers, json=body, timeout=30)
        
        if response.status_code != 200:
            print(f"   ⚠️ Ошибка API: {response.status_code}")
            print(f"   {response.text[:200]}")
            return {"category": "error", "solution": f"API error: {response.status_code}"}
        
        result = response.json()
        
        if "result" in result and "alternatives" in result["result"]:
            answer = result["result"]["alternatives"][0]["message"]["text"]
            
            import re
            json_match = re.search(r'\{.*\}', answer, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return {
                    "category": data.get("category", "unknown"),
                    "solution": data.get("solution", "Решение не предложено")
                }
        
        return {"category": "unknown", "solution": "Не удалось распознать ответ"}
    
    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
        return {"category": "error", "solution": str(e)}

def read_tasks(filename="tasks.txt"):
    """Читает задачи из файла"""
    if not os.path.exists(filename):
        print(f"❌ Файл {filename} не найден!")
        return []
    
    with open(filename, 'r', encoding='utf-8') as f:
        tasks = [line.strip() for line in f if line.strip()]
    return tasks

def save_results_json(results, filename="classified_tasks.json"):
    """Сохраняет в JSON"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=4)
    print(f"✅ JSON сохранён: {filename}")

def save_results_csv(results, filename="classified_tasks.csv"):
    """Сохраняет в CSV"""
    import csv
    with open(filename, 'w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Задача", "Категория", "Решение"])
        for r in results:
            writer.writerow([r["task"], r["category"], r["solution"]])
    print(f"✅ CSV сохранён: {filename}")

def print_stats(results):
    """Выводит статистику"""
    categories = {}
    for r in results:
        cat = r["category"]
        categories[cat] = categories.get(cat, 0) + 1
    
    print("\n📊 Статистика:")
    emoji = {"bug": "🐛", "feature": "✨", "question": "❓", "improvement": "⚡", "error": "❌", "unknown": "❓"}
    for cat, count in categories.items():
        print(f"   {emoji.get(cat, '📌')} {cat}: {count}")

def main():
    print("=" * 50)
    print("🤖 AI Автоматизатор задач (YandexGPT)")
    print("=" * 50)
    
    tasks = read_tasks("tasks.txt")
    if not tasks:
        print("❌ Нет задач для обработки. Создайте файл tasks.txt")
        return
    
    print(f"\n📋 Найдено задач: {len(tasks)}")
    print("⏳ Обработка...\n")
    
    results = []
    for i, task in enumerate(tasks, 1):
        print(f"[{i}/{len(tasks)}] {task[:60]}...")
        classification = classify_task(task)
        results.append({
            "task": task,
            "category": classification.get("category", "unknown"),
            "solution": classification.get("solution", "")
        })
    
    save_results_json(results)
    save_results_csv(results)
    print_stats(results)
    
    print("\n✅ Готово!")

if __name__ == "__main__":
    main()
