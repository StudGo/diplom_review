from locust import HttpUser, task, between

class HelpregLoadTest(HttpUser):
    # Пауза между запросами пользователя от 1 до 3 секунд
    wait_time = between(1, 3)

    @task(2)
    def view_participants_list(self):
        """Эмуляция просмотра списка участников"""
        with self.client.get("/api/participants/", catch_response=True) as response:
            if response.status_code in [200, 401, 403]:
                response.success()

    @task(1)
    def view_categories(self):
        """Эмуляция загрузки справочника категорий"""
        with self.client.get("/api/categories/", catch_response=True) as response:
            if response.status_code in [200, 401, 403]:
                response.success()