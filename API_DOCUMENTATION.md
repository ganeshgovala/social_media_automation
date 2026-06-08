# Legal Pages Documentation

This document describes the legal pages (Privacy Policy, Terms of Service, and Data Deletion) available in the Social Media Automation Streamlit application.

## Running the Application

### Prerequisites

All dependencies are listed in `requirements.txt`. Install them with:

```bash
pip install -r requirements.txt
```

### Start the Streamlit App

```bash
streamlit run app.py
```

The app will start on `http://localhost:8501`

## Pages

All legal pages are integrated directly into the Streamlit application as multi-page features:

### 1. Privacy Policy
**Location:** `/Privacy_Policy`

Accessible from the sidebar navigation menu. Displays:
- Information collection practices
- Data usage policies
- Third-party service integrations
- Data storage and security measures
- User rights and contact information

### 2. Terms of Service
**Location:** `/Terms_of_Service`

Accessible from the sidebar navigation menu. Displays:
- Service description
- User responsibilities
- Third-party platform dependencies
- Content ownership
- Liability limitations
- Account suspension policies

### 3. Data Deletion
**Location:** `/Data_Deletion`

Accessible from the sidebar navigation menu. Displays:
- Step-by-step deletion request instructions
- Email template
- Information about data retention
- Processing timeline
- Contact information

## Accessing the Pages

Once the Streamlit app is running at `http://localhost:8501`:

1. **Main Home**: `http://localhost:8501` - Main dashboard
2. **Privacy Policy**: `http://localhost:8501/Privacy_Policy`
3. **Terms of Service**: `http://localhost:8501/Terms_of_Service`
4. **Data Deletion**: `http://localhost:8501/Data_Deletion`

All pages are also accessible via the sidebar navigation menu when running the app.

## Design System

All legal pages use the same "Warm Editorial Fintech" design system as the main app:
- Warm light-gray background (#f2f1ee)
- Coral accent color (#ee5a3c)
- Clean, readable typography
- Consistent styling across all pages

## File Structure

```
social_media_automation/
├── app.py                          # Main Streamlit app
├── pages/
│   ├── 1_Privacy_Policy.py        # Privacy Policy page
│   ├── 2_Terms_of_Service.py      # Terms of Service page
│   └── 3_Data_Deletion.py         # Data Deletion Instructions page
├── requirements.txt
└── API_DOCUMENTATION.md
```

## Customization

To customize the legal pages:

1. **Update Email**: Replace `support@yourdomain.com` with your email address in all three pages
2. **Update Dates**: Change "June 2026" to the current date
3. **Styling**: Modify the CSS in the `st.markdown()` blocks at the top of each page file
4. **Content**: Edit the markdown content in each page file

## Adding More Pages

To add additional pages (FAQ, Privacy Settings, etc.):

1. Create a new file in the `pages/` directory with a numeric prefix:
   ```
   pages/4_FAQ.py
   ```

2. Streamlit automatically adds it to the sidebar menu based on the filename

3. Use the same design system CSS for consistency

## Deployment

When deploying to production:

1. Update all contact email addresses
2. Ensure HTTPS is enabled
3. Keep policies and legal documents up to date
4. Add analytics to track page visits if needed

## Support

For questions or issues, contact: support@yourdomain.com
