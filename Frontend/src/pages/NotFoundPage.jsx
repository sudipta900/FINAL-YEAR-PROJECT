import PageHeader from '../components/ui/PageHeader.jsx'
import Button from '../components/ui/Button.jsx'

export default function NotFoundPage() {
  return (
    <div className="container-site">
      <PageHeader eyebrow="404" title="Page not found" description="The page you were looking for doesn't exist." />
      <Button to="/">Back to home</Button>
    </div>
  )
}
