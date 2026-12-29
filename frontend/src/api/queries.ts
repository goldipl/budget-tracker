import {
  MutationCache,
  QueryCache,
  QueryClient,
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import type { operations } from "./schema";
import { ApiError, client, unwrap } from "./client";
import type { Transaction, TransactionRequest } from "./client";

export type TransactionParams = NonNullable<operations["transactions_list"]["parameters"]["query"]>;

const ME = ["me"];
// Wspólny początek kluczy wszystkich danych: jeden zapis może zmienić i listę, i podsumowanie
const DATA = ["data"];

export function createQueryClient() {
  // 403 zwykle znaczy, że sesja wygasła. Pytamy serwer, kto jest zalogowany,
  // a Layout w razie potrzeby pokaże logowanie.
  const onError = (error: Error) => {
    if (error instanceof ApiError && error.status === 403) {
      void queryClient.invalidateQueries({ queryKey: ME });
    }
  };
  const queryClient: QueryClient = new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      queries: {
        // Ponawianie ma sens przy awarii, a nie przy błędzie w samym żądaniu (4xx)
        retry: (count, error) =>
          count < 2 && !(error instanceof ApiError && error.status < 500),
      },
    },
  });
  return queryClient;
}

/** Zalogowany użytkownik albo null. */
export function useMe() {
  return useQuery({
    queryKey: ME,
    queryFn: async () => {
      try {
        return await unwrap(client.GET("/api/auth/me/"));
      } catch (error) {
        if (error instanceof ApiError && error.status === 403) return null;
        throw error;
      }
    },
  });
}

export function useLogin() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: { username: string; password: string }) =>
      unwrap(client.POST("/api/auth/login/", { body })),
    onSuccess: (user) => {
      // W pamięci mogły zostać dane poprzedniego użytkownika
      queryClient.removeQueries({ queryKey: DATA });
      queryClient.setQueryData(ME, user);
    },
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => unwrap(client.POST("/api/auth/logout/")),
    onSuccess: () => {
      queryClient.setQueryData(ME, null);
      queryClient.removeQueries({ queryKey: DATA });
    },
  });
}

export function useTransactions(query: TransactionParams) {
  return useQuery({
    queryKey: [...DATA, "transactions", query],
    queryFn: async () => {
      const page = await unwrap(client.GET("/api/transactions/", { params: { query } }));
      return { count: page.count, results: page.results as Transaction[] };
    },
    // Przy zmianie strony lub filtra poprzednia lista zostaje, aż przyjdzie nowa
    placeholderData: keepPreviousData,
  });
}

export function useTransaction(id: number | undefined) {
  return useQuery({
    queryKey: [...DATA, "transactions", id],
    queryFn: async () =>
      (await unwrap(
        client.GET("/api/transactions/{id}/", { params: { path: { id: id as number } } }),
      )) as Transaction,
    enabled: id !== undefined,
  });
}

export function useSummary(query: Omit<TransactionParams, "page"> = {}) {
  return useQuery({
    queryKey: [...DATA, "summary", query],
    queryFn: () => unwrap(client.GET("/api/summary/", { params: { query } })),
    placeholderData: keepPreviousData,
  });
}

export function useCategories() {
  return useQuery({
    queryKey: [...DATA, "categories"],
    queryFn: () => unwrap(client.GET("/api/categories/")),
  });
}

/** Mutacja, po której wszystkie dane są pobierane od nowa. */
function useDataMutation<Input, Output>(mutationFn: (input: Input) => Promise<Output>) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: DATA }),
  });
}

type WithId<T> = { id?: number; body: T };

export function useSaveTransaction() {
  return useDataMutation(({ id, body }: WithId<TransactionRequest>) =>
    id === undefined
      ? unwrap(client.POST("/api/transactions/", { body }))
      : unwrap(client.PUT("/api/transactions/{id}/", { params: { path: { id } }, body })),
  );
}

export function useDeleteTransaction() {
  return useDataMutation((id: number) =>
    unwrap(client.DELETE("/api/transactions/{id}/", { params: { path: { id } } })),
  );
}

export function useSaveCategory() {
  return useDataMutation(({ id, body }: WithId<{ name: string }>) =>
    id === undefined
      ? unwrap(client.POST("/api/categories/", { body }))
      : unwrap(client.PUT("/api/categories/{id}/", { params: { path: { id } }, body })),
  );
}

export function useDeleteCategory() {
  return useDataMutation((id: number) =>
    unwrap(client.DELETE("/api/categories/{id}/", { params: { path: { id } } })),
  );
}
