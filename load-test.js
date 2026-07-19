import http from 'k6/http';
import { check, sleep } from 'k6';

// Настройки нагрузки
export const options = {
    stages: [
        { duration: '30s', target: 20 }, // Плавно разгоняемся до 20 виртуальных пользователей
        { duration: '1m', target: 20 },  // Держим нагрузку 20 пользователей 1 минуту
        { duration: '10s', target: 0 },  // Снижаем нагрузку до 0
    ],
};

export default function () {
    const baseUrl = 'http://localhost:8000';

    // Генерируем случайного пользователя, чтобы база не ругалась на дубликаты
    const username = `user_${__VU}_${__ITER}`;
    const password = 'super_password';

    // 1. Регистрация
    let regRes = http.post(`${baseUrl}/register?username=${username}&password=${password}`);
    check(regRes, { 'status is 200 (register)': (r) => r.status === 200 });
    sleep(0.1);

    // 2. Авторизация
    let loginRes = http.post(`${baseUrl}/login?username=${username}&password=${password}`);
    let checkLogin = check(loginRes, { 'status is 200 (login)': (r) => r.status === 200 });

    if (checkLogin) {
        const token = loginRes.json().token;

        // 3. Запрос данных пользователя по токену
        let params = { headers: { 'Authorization': token } };
        let userRes = http.get(`${baseUrl}/user`, params);
        check(userRes, {
            'status is 200 (user)': (r) => r.status === 200,
            'name is correct': (r) => r.json().full_name === 'John Doe'
        });
    }

    sleep(1); // Пауза между итерациями одного пользователя
}