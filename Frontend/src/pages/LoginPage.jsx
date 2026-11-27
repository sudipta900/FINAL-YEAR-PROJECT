import PageHeader from '../components/ui/PageHeader.jsx'
import Button from '../components/ui/Button.jsx'

export default function LoginPage() {
  return (
    <div className="container-site">
      <PageHeader
        eyebrow="Account"
        title="Sign-in is not configured"
        description="Authentication is provided by your backend or institution's identity provider. Connect it to enable user accounts — until then, the platform is available without signing in."
      />
      <Button to="/analyze">Continue to Analyze</Button>
    </div>
  )
}
