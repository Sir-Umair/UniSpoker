const API_BASE = "http://localhost:8001";

export async function fetcher(endpoint: string, options?: RequestInit) {
  const url = `${API_BASE}${endpoint}`;
  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => null);
    let errorMessage = `API Error: ${response.statusText}`;
    
    if (errorData?.detail) {
      if (Array.isArray(errorData.detail)) {
        errorMessage = errorData.detail.map((e: any) => `${e.loc?.slice(1)?.join('.') || 'Field'} - ${e.msg}`).join(', ');
      } else if (typeof errorData.detail === 'string') {
        errorMessage = errorData.detail;
      } else {
        errorMessage = JSON.stringify(errorData.detail);
      }
    }
    
    throw new Error(errorMessage);
  }

  return response.json();
}

// Student CRUD API calls
export const getStudents = () => fetcher("/students");
export const getStudent = (id: string) => fetcher(`/students/${id}`);
export const createStudent = (data: any) => fetcher("/students", { method: "POST", body: JSON.stringify(data) });
export const updateStudent = (id: string, data: any) => fetcher(`/students/${id}`, { method: "PUT", body: JSON.stringify(data) });
export const deleteStudent = (id: string) => fetcher(`/students/${id}`, { method: "DELETE" });

// RAG and Scraping API calls
export const queryRAG = (query: string, student_id?: string, target_university?: string) => 
  fetcher("/query", { method: "POST", body: JSON.stringify({ query, student_id, target_university }) });

export const scrapeUniversity = (university_name: string) => 
  fetcher("/scrape", { method: "POST", body: JSON.stringify({ university_name }) });

// University Admin API calls
export const getUniversities = () => fetcher("/universities");
export const updateUniversity = (id: string, data: any) => fetcher(`/universities/${id}`, { method: "PUT", body: JSON.stringify(data) });
export const deleteUniversity = (id: string) => fetcher(`/universities/${id}`, { method: "DELETE" });
