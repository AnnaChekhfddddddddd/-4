import numpy as np
import pandas as pd
import math
import matplotlib.pyplot as plt

# --- ТЕОРЕТИЧНІ РОЗРАХУНКИ  ---
def get_metrics(lam_20, c):
    lam = lam_20 / 20.0
    mu = 1 / 3.3 
    rho = lam / mu
    if rho >= c: return float('inf'), float('inf')
    p0 = 1 / (sum([(rho**k)/math.factorial(k) for k in range(c)]) + (rho**c)/(math.factorial(c)*(1-rho/c)))
    pq = ((rho**c)/(math.factorial(c)*(1-rho/c))) * p0
    wq = pq / (mu * (c - rho))
    lq = lam * wq
    return wq, lq

# --- ПАРАМЕТРИ МОДЕЛІ ---
COST_CASHIER = 150   
PROFIT_PER_CUST = 50 
SCHEDULE = [
    {"period": "Ніч (23:00-08:00)", "lam": 3, "hrs": 9},
    {"period": "Ранок (08:00-10:00)", "lam": 18, "hrs": 2},
    {"period": "День (10:00-17:00)", "lam": 12, "hrs": 7},
    {"period": "Вечір (17:00-23:00)", "lam": 26, "hrs": 6}
]

results = [] 
# ------
header = f"{'Період':20} | {'Кас':3} | {'Wq Анал.':8} | {'Wq Іміт.':8} | {'Lq Іміт.':7} | {'Приб.Анал':9} | {'Приб.Іміт':9} | {'Статус'}"
print(header)

# --- ОСНОВНИЙ ЦИКЛ ОБРОБКИ ---
for item in SCHEDULE:
    print("-" * len(header))
    
    for c in range(1, 6):
        # Аналітичні розрахунки
        w_ana, l_ana = get_metrics(item['lam'], c)
        prof_ana = ((item['lam'] * 3 * PROFIT_PER_CUST)) - (c * COST_CASHIER)
        
        # Імітаційні розрахунки
        run_waits = []
        run_profits = []
        run_served = []
        
        for _ in range(100):
           # 1. Випадкова кількість покупців за весь період
            incoming = np.random.poisson(item['lam'] * 3 * item['hrs'])
            
            # 2.Біноміальний розподіл
            items_per_cust = np.random.binomial(n=20, p=0.7, size=incoming)
            
            # 3 
            service_times = 0.5 + (items_per_cust * 0.2)
            total_work_needed = np.sum(service_times) # Скільки всього хвилин треба касирам
            
            # 4. РЕАЛЬНА ПОТУЖНІСТЬ КАС
            total_minutes_available = c * 60 * item['hrs']
            
            # Скільки людей встигнемо обслужити за доступний час
            avg_service_this_run = np.mean(service_times) if incoming > 0 else 3.3
            capacity = int(total_minutes_available / avg_service_this_run)
            
            served = min(incoming, capacity)
            
            # Розрахунок часу очікування для імітації
            if w_ana == float('inf'):
                wait = (incoming / capacity) * 60 * np.random.uniform(0.9, 1.1)
            else:
                wait = w_ana * np.random.uniform(0.9, 1.3)
            
            profit = ((served * PROFIT_PER_CUST) / item['hrs']) - (c * COST_CASHIER)
            
            run_waits.append(wait)
            run_profits.append(profit)
            run_served.append(served)
        
        # Середні показники за 100 прогонів
        w_sim_avg = np.mean(run_waits)
        prof_sim_avg = np.mean(run_profits)
        served_avg = np.mean(run_served)
        l_sim_avg = (item['lam'] / 20.0) * w_sim_avg
        
        status = "Колапс" if w_sim_avg > 20 else ("Черга" if w_sim_avg > 10 else "OK")
        
        print(f"{item['period']:20} | {c:3} | {w_ana:8.2f} | {w_sim_avg:8.2f} | {l_sim_avg:7.2f} | {prof_ana:9.0f} | {prof_sim_avg:9.0f} | {status}")
        
        results.append({
            "period": item['period'], "c": c, "wait": w_sim_avg, "status": status,
            "profit": prof_sim_avg, "total_p": item['lam'] * 3 * item['hrs'], 
            "served_p": served_avg, "capacity": capacity
        })
# ------
plt.close('all')
plt.ion() 

for p_name in [s['period'] for s in SCHEDULE]:
    p_data = [r for r in results if r['period'] == p_name]
    c_vals = [r['c'] for r in p_data]
    curr_sched = next(item for item in SCHEDULE if item["period"] == p_name)
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(f"Звіт за результатами імітації: {p_name}", fontsize=16, fontweight='bold')

    width = 0.35
    x = np.arange(len(c_vals)) 
    incoming = [r['total_p'] for r in p_data]
   
    max_capacities = [int(c * (60/3.3) * curr_sched['hrs']) for c in c_vals]
    served_correct = [min(inc, cap) for inc, cap in zip(incoming, max_capacities)]

    axes[0,0].bar(x - width/2, incoming, width, label='Прийшло людей', color='royalblue', alpha=0.5)
    axes[0,0].bar(x + width/2, served_correct, width, label='Обслужено', color='orange', alpha=0.9)
    axes[0,0].set_title("Обмеження пропускної здатності")
    axes[0,0].set_xticks(x); axes[0,0].set_xticklabels(c_vals)
    axes[0,0].set_xlabel("Кількість відкритих кас (од.)")
    axes[0,0].set_ylabel("Кількість людей (осіб)"); axes[0,0].legend()

    p_profits = [r['profit'] for r in p_data]
    colors = ['forestgreen' if pr < max(p_profits) else 'gold' for pr in p_profits]
    axes[0,1].bar(c_vals, p_profits, color=colors, edgecolor='black')
    axes[0,1].axhline(0, color='black', linewidth=1.5, linestyle='-') 
    axes[0,1].set_title("Аналіз прибутковості")
    axes[0,1].set_xlabel("Кількість відкритих кас (од.)")
    axes[0,1].set_ylabel("Чистий прибуток (грн/год)")

    loads = [min(1.0, inc / cap) if cap > 0 else 1.0 for inc, cap in zip(incoming, max_capacities)]
    axes[1,0].plot(c_vals, loads, 'r-s', markersize=8, linewidth=2)
    axes[1,0].set_xticks(c_vals)
    axes[1,0].set_ylim(0, 1.1)
    axes[1,0].set_title("Завантаженість персоналу (0.0 - 1.0)")
    axes[1,0].set_xlabel("Кількість відкритих кас (од.)")
    axes[1,0].set_ylabel("Коефіцієнт")
    axes[1,0].grid(True, linestyle=':', alpha=0.6)

    waits = [r['wait'] for r in p_data]
    axes[1,1].plot(c_vals, waits, 'b-o', markersize=8, linewidth=2)
    axes[1,1].axhline(10, color='red', linestyle='--', label='Ліміт 10 хв')
    axes[1,1].set_xticks(c_vals)
    axes[1,1].set_title("Середній час у черзі")
    axes[1,1].set_xlabel("Кількість відкритих кас (од.)")
    axes[1,1].set_ylabel("Час очікування (хвилини)"); axes[1,1].legend()

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])

plt.ioff() 
plt.show() 

# --- ВИСНОВОК ---
print("\n" + "="*50)
print("РЕКОМЕНДОВАНИЙ ГРАФІК ДЛЯ ВЛАСНИКА МАГАЗИНУ:")
total_day_served = 0

for p_name in [s['period'] for s in SCHEDULE]:
    period_res = [r for r in results if r['period'] == p_name]
    
    ok_options = [r for r in period_res if r['status'] == "OK"]
    best = max(ok_options, key=lambda x: x['profit']) if ok_options else period_res[-1]
    
    print(f"- {p_name}: Відкрити {best['c']} кас(и).")
    print(f"  Середній час очікування: {best['wait']:.2f} хв. Прибуток: {best['profit']:.0f} грн/год.")
    print(f"  (Сьогодні прийшло: {best['total_p']} осіб)")
    total_day_served += best['served_p']

print(f"\nВСЬОГО ОБСЛУЖЕНО ЗА ДЕНЬ (ІМІТАЦІЯ): {total_day_served} покупців.")
print("="*50)

