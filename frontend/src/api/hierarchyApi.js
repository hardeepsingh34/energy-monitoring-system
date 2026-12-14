import axiosClient from './axiosClient';
export const hierarchyApi = {
  list: () => axiosClient.get('/hierarchies'),
  get: id => axiosClient.get(`/hierarchies/${id}`),
  create: data => axiosClient.post('/hierarchies', data),
  update: (id, data) => axiosClient.put(`/hierarchies/${id}`, data),
  devices: () => axiosClient.get('/history/devices'),
};
