"""Read-only, loopback-only performance exercise. One authenticated mechanic."""
import os
import time

from locust import HttpUser, LoadTestShape, constant_pacing, events, task
from locust.exception import StopUser

LOCAL = 'http://127.0.0.1:18224'


class Mechanic(HttpUser):
    host = LOCAL
    wait_time = constant_pacing(2)

    def on_start(self):
        if self.host != LOCAL or not os.getenv('LOCAL_SESSION'):
            raise StopUser()
        self.client.trust_env = False
        self.client.cookies.set('sessionid', os.environ['LOCAL_SESSION'])

    @task
    def list_orders(self):
        for path in ('/', '/api/orders/'):
            with self.client.get(path, allow_redirects=False, timeout=3, catch_response=True) as response:
                if response.status_code != 200:
                    response.failure(f'HTTP {response.status_code}')
                    return
                if path == '/api/orders/' and 'results' not in response.json():
                    response.failure('Missing order list')
                    return


class Steps(LoadTestShape):
    def tick(self):
        if self.runner.stats.total.num_failures:
            return None
        # Stop at the first error, or at the local exercise safety limit.
        for until, count, rate in [(24, 10, 1), (56, 50, 5), (80, 100, 5)]:
            if self.get_run_time() < until:
                return count, rate
        return None


@events.request.add_listener
def measure(name, response_time, response, **kwargs):
    print(f'{time.time():.4f},{name},{response_time:.3f},{response.status_code}', flush=True)
