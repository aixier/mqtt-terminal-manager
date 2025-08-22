import requests
from urllib.parse import quote

class RabbitMQClient:
    def __init__(self, api_url, username, password):
        self.api_url = api_url
        self.username = username
        self.password = password

    def get_node(self, node_name):
        """获取节点信息"""
        url = f"{self.api_url}/nodes/{node_name}"
        response = requests.get(url, auth=(self.username, self.password), timeout=30)
        if response.status_code == 200:
            return response.json()
        else:
            self._handle_error_response(response)

    def get_queue(self, queue_name, vhost="/"):
        """获取队列详细信息"""
        encoded_vhost = quote(vhost, safe='')
        url = f"{self.api_url}/queues/{encoded_vhost}/{queue_name}"
        response = requests.get(url, auth=(self.username, self.password), timeout=30)
        if response.status_code == 200:
            return response.json()
        else:
            self._handle_error_response(response)

    def get_exchange(self, exchange_name, vhost="/"):
        """获取交换机详细信息"""
        encoded_vhost = quote(vhost, safe='')
        url = f"{self.api_url}/exchanges/{encoded_vhost}/{exchange_name}"
        response = requests.get(url, auth=(self.username, self.password), timeout=30)
        if response.status_code == 200:
            return response.json()
        else:
            self._handle_error_response(response)

    def delete_exchange(self, exchange_name, vhost="/"):
        """删除交换机"""
        encoded_vhost = quote(vhost, safe='')
        url = f"{self.api_url}/exchanges/{encoded_vhost}/{exchange_name}"
        response = requests.delete(url, auth=(self.username, self.password), timeout=30)
        if response.status_code in (204, 200):
            return True
        else:
            self._handle_error_response(response)
            return False

    def get_queue_bindings(self, queue_name, vhost="/"):
        """获取队列的绑定关系"""
        encoded_vhost = quote(vhost, safe='')
        url = f"{self.api_url}/queues/{encoded_vhost}/{queue_name}/bindings"
        response = requests.get(url, auth=(self.username, self.password), timeout=30)
        if response.status_code == 200:
            return response.json()
        else:
            self._handle_error_response(response)

    def bind_queue(self, queue_name, exchange_name, routing_key="", arguments=None, vhost="/"):
        """绑定队列到交换机"""
        if arguments is None:
            arguments = {}
        
        encoded_vhost = quote(vhost, safe='')
        url = f"{self.api_url}/bindings/{encoded_vhost}/e/{exchange_name}/q/{queue_name}"
        
        payload = {
            "routing_key": routing_key,
            "arguments": arguments
        }
        
        response = requests.post(
            url, 
            json=payload,
            auth=(self.username, self.password),
            timeout=30
        )
        
        if response.status_code in (201, 204):
            return True
        else:
            self._handle_error_response(response)
            return False

    def unbind_queue(self, queue_name, exchange_name, routing_key="", vhost="/"):
        """解除队列与交换机的绑定"""
        encoded_vhost = quote(vhost, safe='')
        encoded_routing_key = quote(routing_key, safe='')
        
        # 首先获取所有绑定找到对应的绑定properties
        bindings = self.get_queue_bindings(queue_name, vhost)
        target_binding = None
        
        for binding in bindings:
            if binding.get("source") == exchange_name and binding.get("routing_key") == routing_key:
                target_binding = binding
                break
        
        if not target_binding:
            raise ValueError(f"找不到匹配的绑定: queue={queue_name}, exchange={exchange_name}, routing_key={routing_key}")
        
        props = target_binding.get("properties_key", "")
        url = f"{self.api_url}/bindings/{encoded_vhost}/e/{exchange_name}/q/{queue_name}/{encoded_routing_key}/{props}"
        
        response = requests.delete(
            url,
            auth=(self.username, self.password),
            timeout=30
        )
        
        if response.status_code in (200, 204):
            return True
        else:
            self._handle_error_response(response)
            return False

    def _handle_error_response(self, response):
        # This method should be implemented to handle error responses from the API
        # It should log the error, possibly raise an exception, or return a meaningful error message
        pass 