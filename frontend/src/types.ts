export interface Post {
  id: number;
  topic: string | null;
  platform: string | null;
  content: string | null;
  status: string | null;
  created_at: string | null;
  scheduled_time: string | null;
  published_time: string | null;
  external_url: string | null;
  error_message: string | null;
  selected_creative_path: string | null;
}

export interface DashboardSummary {
  draft_count: number;
  approved_count: number;
  published_count: number;
  failed_count: number;
  account_count: number;
}

export interface StatusSlice {
  status: string;
  label: string;
  count: number;
}

export interface ActivityPoint {
  date: string;
  published: number;
}

export interface DashboardTotals {
  impressions: number;
  engagements: number;
  average_engagement_rate: number;
  analysed_posts: number;
}

export interface DashboardResponse {
  summary: DashboardSummary;
  posted_so_far: number;
  published_today: number;
  scheduled_upcoming: number;
  totals: DashboardTotals;
  status_breakdown: StatusSlice[];
  activity: ActivityPoint[];
  upcoming: Post[];
  recent_drafts: Post[];
}

export interface PublishResult {
  published: boolean;
  post: Post;
  error: string | null;
}

export interface GenerateScore {
  original_score: number;
  final_score: number;
  improved: boolean;
}

export interface GenerateResponse {
  post: Post;
  score: GenerateScore | null;
}

export interface AnalyticsSummary {
  total_posts: number;
  analysed_posts: number;
  total_impressions: number;
  total_engagements: number;
  average_engagement_rate: number;
  impressions_available: boolean;
  last_sync: string | null;
}

export interface TrendPoint {
  date: string;
  impressions: number;
  likes: number;
  comments: number;
  reposts: number;
  engagement: number;
}

export interface TopPost {
  post_id: number;
  topic: string | null;
  content_preview: string;
  external_url: string | null;
  impressions: number | null;
  comments: number | null;
  engagement_rate: number | null;
  [key: string]: unknown;
}

export interface Account {
  id: number;
  platform: string | null;
  account_name: string | null;
  platform_user_id: string | null;
  profile_picture: string | null;
  is_active: number | null;
}

export interface AuthUrl {
  auth_url: string;
  configured: boolean;
}

export interface Creative {
  id: number;
  post_id: number;
  variant_id: string | null;
  layout: string | null;
  headline: string | null;
  caption: string | null;
  cta: string | null;
  image_query: string | null;
  image_url: string | null;
  selected: boolean;
}

export interface IntelTopPost {
  post_id: number;
  content: string | null;
  hook_type: string | null;
  cta_type: string | null;
  length_bucket: string | null;
  category: string | null;
  engagement_rate: number | null;
  engagement: number;
  comments: number;
}

export interface IntelRecommendation {
  type: string;
  key: string;
  statement: string;
  confidence: number;
  sample_size: number;
  updated_at: string | null;
}

export interface Intelligence {
  best_hooks: Record<string, unknown>;
  best_ctas: Record<string, unknown>;
  best_lengths: Record<string, unknown>;
  top_posts: IntelTopPost[];
  comments: {
    top_questions?: string[];
    top_topics?: string[];
    frequently_requested_examples?: string[];
    comments_analyzed?: number;
  };
  recommendations: IntelRecommendation[];
}

export interface Playbook {
  hooks?: string[];
  structures?: string[];
  formatting?: string[];
  ideal_length?: string;
  hashtag_norms?: string;
  trending_keywords?: string[];
  engagement_tips?: string[];
}

export interface StrategyResponse {
  playbook: Playbook | null;
  active: boolean;
  last_refreshed: string | null;
  age_days: number | null;
  source_count: number;
  sources: { title: string; url: string | null; source: string | null }[];
}

export interface OpenRouterModel {
  id: string;
  name: string;
  description?: string;
  context_length?: number;
  pricing?: {
    prompt?: string;
    completion?: string;
  };
  top_provider?: {
    is_moderated?: boolean;
  };
}

export interface OpenRouterModelsResponse {
  data: OpenRouterModel[];
}

export interface ProfileSettings {
  model: string;
}

export interface WeeklyReport {
  id: number;
  week_start: string | null;
  week_end: string | null;
  total_posts: number;
  total_impressions: number;
  total_engagements: number;
  average_engagement_rate: number;
  best_post_id: number | null;
  lowest_post_id: number | null;
  recommendations: string[];
  generated_at: string | null;
}
