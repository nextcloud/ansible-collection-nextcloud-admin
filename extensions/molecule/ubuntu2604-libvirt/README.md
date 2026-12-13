# Ubuntu 26.04 libvirt smoke test

This scenario installs the latest Nextcloud with Ubuntu's PHP 8.5, Apache,
Redis, MariaDB, and a self-signed certificate. The credentials are for the
disposable VM only. The certificate is not a production default.

Install Molecule, the Vagrant driver (`molecule-plugins[vagrant]`), the
`community.vagrant` collection, Vagrant with the `vagrant-libvirt` plugin,
and the collection's dependencies. Install the pinned libvirt box first:

```sh
vagrant box add cloudsoe/ubuntu-26.04 https://boxes.cloudsoe.com/cloudsoe/ubuntu-26.04.json --provider libvirt --box-version 202611.15.0
molecule converge -s ubuntu2604-libvirt
molecule verify -s ubuntu2604-libvirt
```

The box is a third-party image based on Ubuntu's cloud image. Vagrant verifies
its checksum using the publisher's metadata. `molecule destroy -s
ubuntu2604-libvirt` removes the disposable VM when finished.

## GitHub Actions experiment

The separate `libvirt Molecule experiment` workflow runs the full scenario on a
GitHub-hosted Ubuntu runner. It checks for `/dev/kvm` before installing the VM
dependencies and fails with a message if KVM is unavailable. The job has a
60-minute timeout and attempts cleanup even if the scenario fails or is
cancelled. GitHub-hosted nested virtualization is not officially supported, so
availability and reliability must be established experimentally.

For the initial fork experiment, pushing to `libvirt-github-ci` starts the
workflow. Manual dispatch is available once the workflow exists on the
repository's default branch. The existing container CI is unchanged.
