import { apiRequest } from './client';

export type ApplicationStatus = 'evaluated' | 'skipped' | 'applied' | 'interviewing' | 'rejected' | 'offer';

export type Application = {
  id: string;
  job_id: string;
  profile_id: string;
  company: string | null;
  title: string | null;
  applied_at: string | null;
  follow_up_on?: string | null;
  status?: ApplicationStatus;
  resume_variant_id: string | null;
  note: string | null;
  fit_score?: number | null;
  fit_recommendation?: string | null;
};

export function listApplications(profileId: string): Promise<Application[]> {
  return apiRequest<Application[]>(`/jobs/profiles/${encodeURIComponent(profileId)}/applications`);
}

export function updateApplicationStatus(
  profileId: string,
  applicationId: string,
  status: ApplicationStatus,
): Promise<Application> {
  return apiRequest<Application>(
    `/jobs/profiles/${encodeURIComponent(profileId)}/applications/${encodeURIComponent(applicationId)}`,
    { method: 'PATCH', body: JSON.stringify({ status }) },
  );
}
