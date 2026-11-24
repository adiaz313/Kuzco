"""Explicit local residency management for the routing experiment, not an agent tool."""
import http.client
import json
from pathlib import Path
import re
import subprocess
import time
from models import MODELS, model_id
from configuration import load


def api(path, body=None):
    connection = http.client.HTTPConnection('localhost', load()['port'], timeout=120)
    try:
        connection.request('POST' if body is not None else 'GET', path,
                           json.dumps(body) if body is not None else None,
                           {'Content-Type': 'application/json'})
        response = connection.getresponse()
        result = json.loads(response.read())
        if response.status != 200:
            raise RuntimeError(f'Local residency API HTTP {response.status}')
        return result
    finally:
        connection.close()


class ModelSession:
    def __init__(self, request=api, process=subprocess.run):
        self.request, self.process = request, process
        self.events = []

    @staticmethod
    def _lms():
        return str(Path.home() / '.lmstudio/bin/lms')

    def _available(self, target):
        try:
            result = self.process([self._lms(), 'ls', '--llm', '--json'],
                                  capture_output=True, text=True, timeout=30)
        except Exception as error:
            raise RuntimeError(
                'Could not verify installed local models; the current model was left loaded.') from error
        if result.returncode:
            raise RuntimeError(
                'Could not verify installed local models; the current model was left loaded.')
        try:
            models = json.loads(result.stdout)
        except (TypeError, json.JSONDecodeError) as error:
            raise RuntimeError(
                'LM Studio returned an invalid installed-model inventory; the current model was left loaded.') from error
        if not isinstance(models, list) or any(
                not isinstance(model, dict) or not isinstance(model.get('modelKey'), str)
                or not model['modelKey'].strip() for model in models):
            raise RuntimeError(
                'LM Studio returned an invalid installed-model inventory; the current model was left loaded.')
        normalized = re.sub(r'[^a-z0-9]', '', target.casefold())
        available = {model['modelKey'] for model in models}
        if not any(normalized in re.sub(r'[^a-z0-9]', '', key.casefold())
                   for key in available):
            raise RuntimeError(
                f"Requested local model '{target}' is not installed; the current model was left loaded. "
                "Use the default reasoning model or install the requested development model explicitly.")

    def _load(self, role, target):
        return self.process([self._lms(), 'load', target,
            '--context-length', '8192' if role == 'fast' else '16384', '--parallel', '1',
            '--identifier', target, '-y'], capture_output=True, text=True, timeout=120)

    def _restore(self, original, event):
        restored = []
        for target in original:
            role = next((name for name, value in MODELS.items() if value == target), 'reasoning')
            try:
                result = self._load(role, target)
                if result.returncode:
                    event['restore_error'] = result.stderr[-1000:]
                    return False
                restored.append(target)
            except Exception as error:
                event['restore_error'] = str(error)
                return False
        try:
            models = self.request('/api/v1/models')['models']
            loaded = {instance['id'] for model in models
                      for instance in model.get('loaded_instances', [])}
        except Exception as error:
            event['restore_error'] = 'Could not verify restoration: ' + str(error)
            return False
        if any(target not in loaded for target in original):
            event['restore_error'] = 'Restored model did not become available'
            return False
        event['restored'] = restored
        return True

    def ensure(self, role):
        target = model_id(role)
        started = time.perf_counter()
        event = {'target': role, 'unload_s': 0.0, 'load_s': 0.0}
        self.events.append(event)
        del self.events[:-20]
        try:
            models = self.request('/api/v1/models')['models']
            loaded = [i['id'] for m in models for i in m.get('loaded_instances', [])]
            if target in loaded:
                event['reused'] = True
                return event
            # lms ls reports downloaded models. Configuration alone is not
            # evidence that a destructive switch target is available.
            self._available(target)
            original = [other for other in MODELS.values() if other in loaded]
            # Only our configured model identities may be unloaded. No arbitrary model control.
            for other in original:
                mark = time.perf_counter()
                self.request('/api/v1/models/unload', {'instance_id': other})
                event['unload_s'] += time.perf_counter() - mark
            mark = time.perf_counter()
            try:
                result = self._load(role, target)
                if result.returncode:
                    event['load_error'] = result.stderr[-1000:]
                    raise RuntimeError('Local model load failed')
                models = self.request('/api/v1/models')['models']
                instances = [i for m in models for i in m.get('loaded_instances', []) if i['id'] == target]
                if not instances:
                    raise RuntimeError('Requested local model did not become available')
                event['config'] = instances[0]['config']
                return event
            except Exception as error:
                restored = self._restore(original, event) if original else True
                state = ('previous model restored' if original and restored else
                         'previous model restoration failed' if original else
                         'no resident configured model was unloaded')
                raise RuntimeError(f'Local model switch failed; {state}') from error
            finally:
                event['load_s'] = time.perf_counter() - mark
        except Exception as error:
            event['error'] = str(error)
            raise
        finally:
            event['total_s'] = time.perf_counter() - started
