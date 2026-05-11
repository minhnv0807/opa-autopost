import { useMutation } from "@tanstack/react-query";

import api from "../lib/api";

interface LoginInput {
  username: string;
  password: string;
}

interface LoginResponse {
  access_token: string;
  token_type: string;
  username: string;
}

export function useLogin() {
  return useMutation({
    mutationFn: async (input: LoginInput) => {
      const { data } = await api.post<LoginResponse>("/api/auth/login", input);
      return data;
    },
  });
}
